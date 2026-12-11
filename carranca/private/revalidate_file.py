"""
Revalidate one SEP's stored file

Second layer of the "Validar Visíveis" feature (Refs #61):
runs a file, already stored, through `data_validate` again
(eg the validator or the SEP's spatial data was updated).

    - Service function, no request/template: sep_validate.py (POST) calls it
      with `ExportGrid.id` (the user_data_files.id of the SEP's last file).
    - The process runs as `app_user`, the user responsible for starting it:
      his folders, lock & `id_users`. Only the stored file is read from the sender's folder.
    - The report goes to the SEP's *current* manager (cc adm), or to adm when there is no manager.
    - ProcessData, lock & folders cleanup: validate_process/entry_common.py, shared with validate_file.py.

Part of Canoa `File Validation` Processes (Revalidation)

Equipe da Canoa -- 09.2026 —— 12.2026
mgd
"""

# cSpell: ignore mgmt

from typing import Tuple

from .UserSep import UserSep
from ..helpers.py_helper import is_str_none_or_empty
from ..models.public.user import User
from ..helpers.user_helper import UserFolders
from ..common.app_context_vars import sidekick, app_user
from .received_files.constants import FILE_ORIGIN_STORAGE
from ..common.app_error_assistant import ModuleErrorCode
from .validate_process.ProcessData import ProcessData
from ..helpers.ui_db_texts_manager import UITextsKeys, init_ui_db_texts
from .validate_process.entry_common import (
    ADMITTED,
    ADMIT_LOCK_ERROR,
    ADMIT_FOLDER_ERROR,
    ADMIT_CLEANUP_ERROR,
    admit,
    new_process_data,
    cleanup_folders,
    VALIDATE_PROCESS_SECTION,
)
from ..models.private.mgmt_seps_user import MgmtSepsUser
from ..models.private.user_data_files import UserDataFiles

# (error_code, msg_kind, msg_text): msg_kind is a UITextsKeys.Msg (success, warn or error),
# msg_text is compiled from section validateProcess (RV_UI_SECTION), the one of validate_file.py too
Revalidate_Result = Tuple[int, str, str]
# (error_code, msg_id, msg_args): msg_id is a UI text key of RV_UI_SECTION, msg_args its arguments
# (on error, revalidate_file adds the error code as the first one)
_Revalidate_Key = Tuple[int, str, Tuple[str, ...]]

RV_UI_SECTION = VALIDATE_PROCESS_SECTION
# success msg keys (error_code == 0): the file is now the SEP's current one, or not (validation not finished)
RV_MSG_VALIDATED = "revalidateFileSuccess"
RV_MSG_NOT_VALIDATED = "revalidateFileNotValidated"
RV_MSG_ERROR = "revalidateFileError"


class _Recipient:
    """report recipient, duck-typed as AppUser for email.py"""

    def __init__(self, user: User):
        self.id = user.id
        self.name = user.username
        self.email = user.email


def _revalidate(udf_id: int) -> _Revalidate_Key:
    """
    Revalidates the stored file of the user_data_files record `udf_id`.
    Runs synchronously (~1.5 min): one SEP per request.
    """
    # same as validate_file.py: Cargo imports validate_file
    from .validate_process.process import process_stored

    proc = "revalidate_file"
    error_code_base = ModuleErrorCode.REVALIDATE_FILE.value
    task_code = 10
    pd: ProcessData | None = None
    lock_acquired = False
    remove_user_folders = True
    try:
        task_code += 1  # 11
        if not app_user.is_power:
            return error_code_base + task_code, "secKeyViolation", ()

        task_code += 1  # 12
        udf: UserDataFiles | None = UserDataFiles.get_row(udf_id) if udf_id > 0 else None
        if (
            udf is None
            or not udf.id_users
            or is_str_none_or_empty(udf.ticket)
            or is_str_none_or_empty(udf.file_name)
            or udf.file_size is None
            or udf.file_crc32 is None
        ):
            return error_code_base + task_code, "revalidateFileNoRecord", (str(udf_id),)

        task_code += 1  # 13
        sep_row = MgmtSepsUser.get_sep_row(udf.id_sep) if udf.id_sep else None
        if sep_row is None:
            return error_code_base + task_code, "revalidateFileNoRecord", (str(udf.id_sep),)
        sep_data = UserSep(**sep_row.copy([MgmtSepsUser.user_curr.name]))

        task_code += 1  # 14
        # the report goes to the SEP's current manager, None → adm (see email.py)
        mgr_rows = MgmtSepsUser.get_seps_usr([MgmtSepsUser.user_id.name], None, udf.id_sep)
        mgr_id = mgr_rows[0].user_id if len(mgr_rows) > 0 else None
        mgr_user: User | None = User.get_row(mgr_id) if mgr_id else None
        report_recipient = None if mgr_user is None else _Recipient(mgr_user)
        if mgr_user is None:
            sidekick.display.warn(f"[{proc}]: SEP [{sep_data.fullname}] has no manager, the report goes to adm.")
        elif mgr_user.disabled:
            sidekick.display.warn(f"[{proc}]: The manager {mgr_user.username} of SEP [{sep_data.fullname}] is disabled.")

        task_code += 1  # 15
        cfg, pd = new_process_data(FILE_ORIGIN_STORAGE)  # the working file goes to the uploaded folder
        remove_user_folders = cfg.remove_user_folders
        pd.received_file_name = udf.file_name.strip()
        pd.received_original_name = pd.received_file_name if is_str_none_or_empty(udf.original_name) else udf.original_name
        stored_file_name = f"{udf.ticket.strip()}_{pd.received_file_name}"  # as vw_base_data_files.stored_file_name
        src_full_name = UserFolders(udf.id_users).file_full_name(udf.file_origin, stored_file_name)
        pd.stored_file = (src_full_name, udf.file_size, udf.file_crc32)  # for register.py

        # the work area: lock folder, lock, [init] cleanup (entry_common.py); the `finally` releases the lock
        lock_acquired = (admit_status := admit(pd)) == ADMITTED
        if admit_status == ADMIT_FOLDER_ERROR:
            return error_code_base + task_code + 1, RV_MSG_ERROR, ()  # 16
        elif admit_status == ADMIT_LOCK_ERROR:
            return error_code_base + task_code + 2, "receiveFileAdmit_bad_lock", ()  # 17
        elif admit_status > 0:  # locked by another request: the remaining minutes
            return error_code_base + task_code + 2, "revalidateFileAdmit_wait", (str(admit_status),)  # 17
        elif admit_status == ADMIT_CLEANUP_ERROR:
            return error_code_base + task_code + 3, RV_MSG_ERROR, ()  # 18

        task_code += 4  # 19
        sidekick.display.info(
            f"[{proc}]: {app_user.name} revalidates [{udf.ticket}] of SEP [{sep_data.fullname}]"
            + f", report to {'adm' if report_recipient is None else report_recipient.name}."
        )
        error_code, msg_id, _, cargo = process_stored(app_user, report_recipient, sep_data, pd, src_full_name, udf.file_size, udf.file_crc32)
        if error_code > 0:
            return error_code, msg_id, ()
        elif cargo.validated:
            return 0, RV_MSG_VALIDATED, (pd.user_receipt, cargo.report_sent_to)
        return 0, RV_MSG_NOT_VALIDATED, (pd.user_receipt,)

    except Exception as e:
        sidekick.display.fatal(f"[{proc}]: Exception [{e}], code {error_code_base + task_code}, udf_id [{udf_id}].")
        return error_code_base + task_code, "receiveFileException", (str(task_code),)

    finally:
        # the lock belongs to another request unless acquired here
        if pd is not None and lock_acquired:
            cleanup_folders("exit", pd, remove_user_folders, True)


def revalidate_file(udf_id: int) -> Revalidate_Result:
    """
    Revalidates the stored file of the user_data_files record `udf_id` (see _revalidate)
    and compiles the result message from RV_UI_SECTION: the caller (sep_validate.py) only displays it.
    """
    error_code, msg_id, msg_args = _revalidate(udf_id)

    rv_texts = init_ui_db_texts(RV_UI_SECTION)
    if error_code > 0:
        msg_kind = UITextsKeys.Msg.error
        _, msg_text = rv_texts.set_msg_error(msg_id, (str(error_code), *msg_args))
    elif msg_id == RV_MSG_NOT_VALIDATED:
        # processed, but the validation did not finish: the last validation is still the current one
        msg_kind = UITextsKeys.Msg.warn
        _, msg_text = rv_texts.set_msg_warn(msg_id, msg_args)
    else:
        msg_kind = UITextsKeys.Msg.success
        _, msg_text = rv_texts.set_msg_success(msg_id, msg_args)  # (receipt, report_sent_to)

    return error_code, msg_kind, msg_text


# eof
