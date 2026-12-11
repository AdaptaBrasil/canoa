"""
Performs the complete validation process, of a received file (`process`) or of a stored one (`process_stored`):
    1. Check:    validate file name, size, and process infrastructure
                 (check_stored: the stored file still has the same size & crc32)
    2. Register: save process info (user, file, & times) in DB.users_files
    3. Unzip:    unzip the uploaded file to the data_tunnel shared folder
    4. Spdata:   export spatial data IDs/attributes for `data_validate`
    5. Submit:   send the unzipped files to `data_validate` and wait for the report
    6. Email:    send the validation report to the user
                 (revalidation: to the SEP's current manager (cc adm) or to adm)

    Both flows share the loop & the final DB update (`_run`); `_Flow` holds what differs:
    the log words and the error codes (a revalidation's codes are the upload's + 1000).

    Cargo
        is a class that shares: ProcessData, Params, args, and return values between the modules.

    ProcessData
        is a class that keeps the file & folder names

    Params
        is a class that holds configurable parameters for each module


Part of Canoa `File Validation` Processes

Equipe da Canoa -- 2024 —— 12.2026
mgd
"""

# pyright: reportAttributeAccessIssue=false

from typing import Callable, List, NamedTuple, Tuple
from datetime import datetime

from .unzip import unzip
from .email import email
from .Cargo import Next_Cargo, Cargo
from .check import check, check_stored
from .spdata import spdata
from .submit import submit
from ..AppUser import AppUser
from ..UserSep import UserSep
from .register import register
from .ProcessData import ProcessData
from ...helpers.py_helper import is_str_none_or_empty, now
from ...common.app_error_assistant import ModuleErrorCode
from ...models.private.user_data_files import UserDataFiles
from ...config.ValidateProcessConfig import ValidateProcessConfig

# process_version String(12)
# "2025.02.05",  # process version, 22 new column user_files.sep_id
PROCESS_VERSION = "2025.11.27"  # user can have [0—n] sep.
RV_PROCESS_VERSION = "rv2026.11.06"  # the `rv` prefix marks a revalidation record

# Revalidation error codes: the upload's + 1000 (eg check 225 -> 1225), so a code alone tells upload from revalidation
REVALIDATION_ERROR_OFFSET = 1000


class _Flow(NamedTuple):
    """What differs between the upload and the revalidation run: the log words & the error codes"""

    tag: str  # log tag: "process" | "rv_process"
    noun: str  # "process" | "revalidation"
    name: str  # "validation process" | "revalidation process"
    begun: str  # the first log line
    fatal_start: str  # "Processing uploaded file" | "Revalidating stored file"
    error_offset: int  # 0 | REVALIDATION_ERROR_OFFSET


def process(
    app_user: AppUser,
    sep_data: UserSep,
    file_data: object | str,
    proc_data: ProcessData,
    received_at: datetime,
    valid_ext: List[str],
) -> Tuple[int, str, str]:
    """
    Upload: validates a received (uploaded or downloaded) file
    returns (error_code, msg_error, msg_exception)
    """
    from ...common.app_context_vars import sidekick

    # Create Cargo, with the parameters for the first procedure (check) of the Loop Process
    cargo = Cargo(
        PROCESS_VERSION,
        sidekick.debugging,
        app_user,
        sep_data,
        ValidateProcessConfig(sidekick.debugging),
        proc_data,
        received_at,
        {"file_data": file_data, "valid_ext": valid_ext},  # first module parameters
    )
    receive_method = "downloaded" if proc_data.file_was_downloaded else "uploaded"
    flow = _Flow("process", "process", "validation process", "The validation process has begun", f"Processing {receive_method} file", 0)
    error_code, msg_error, msg_exception, _ = _run(cargo, check, flow)
    return error_code, msg_error, msg_exception


def process_stored(
    app_user: AppUser,
    report_recipient: object | None,
    sep_data: UserSep,
    proc_data: ProcessData,
    src_full_name: str,
    src_file_size: int,
    src_file_crc32: int,
) -> Next_Cargo:
    """
    Revalidation: validates again a file already stored.
    The process runs as `app_user`, the user responsible for starting it (folders, lock, `id_users`),
    only the stored file (`src_full_name`) is in the folder of the user who sent it.

    `report_recipient`: the SEP's current manager (name, email) or None
    returns (error_code, msg_error, msg_exception, cargo), as each module does, eg:
        cargo.validated: the validation finished (set by submit.py), only then
                         the file becomes the SEP's current one (see vw_export_data_files)
        cargo.report_sent_to: the report's "to" addresses (set by email.py)
    """
    from ...common.app_context_vars import sidekick

    cargo = Cargo(
        RV_PROCESS_VERSION,
        sidekick.debugging,
        app_user,
        sep_data,
        ValidateProcessConfig(sidekick.debugging),
        proc_data,
        None,  # received_at: nothing is received
        {"src_full_name": src_full_name, "src_file_size": src_file_size, "src_file_crc32": src_file_crc32},
    )
    cargo.email_texts = "revalidatedFile_email"
    cargo.report_recipient = report_recipient
    flow = _Flow(
        "rv_process",
        "revalidation",
        "revalidation process",
        f"The revalidation process of [{src_full_name}] has begun",
        "Revalidating stored file",
        REVALIDATION_ERROR_OFFSET,
    )
    return _run(cargo, check_stored, flow)


def _run(cargo: Cargo, first_module: Callable[..., Next_Cargo], flow: _Flow) -> Next_Cargo:
    """The loop over [first_module, register, unzip, spdata, submit, email] + the final UserDataFiles.update"""
    from ...common.app_context_vars import sidekick

    process_code = ModuleErrorCode.RECEIVE_FILE_PROCESS.value + flow.error_offset
    current_module_name = __name__.split(".")[-1]

    def _get_next_params(cargo: Cargo) -> Tuple[Cargo, dict]:
        """
        Extracts the parameters of the next procedure,
        initialize cargo and returns to the loop
        """
        params = dict(cargo.next)
        return cargo.init(), params

    def _get_msg_exception(e: Exception, msg_exc: str, code: int) -> str:
        """prepares a complete exception message for the db & log"""
        return f"{flow.tag}: Exception: [{e}]; {current_module_name}.Exception: [{msg_exc}], Code [{code}]."

    def _log(msg):
        log = f"[{flow.tag}]: {msg}"
        return log + ("" if log.endswith(".") else ".")

    def _updated(code):
        msg_ok = f"The {flow.noun} ended without error and t" if code == 0 else "T"
        msg_error = "" if code == 0 else f", although the {flow.noun} ended with error code [{code}]"
        sidekick.display.info(_log(f"{msg_ok}he DB record was updated successfully{msg_error}."))
        return

    error_code = 0
    msg_error = ""
    msg_exception = ""
    # process clock of this request: its lines show [<module>|m:ss.mmm], other users' lines are not touched
    previous_process = sidekick.display.set_process(flow.tag)

    sidekick.display.info(_log(flow.begun))

    """
        Process Loop
        runs all the necessary steps (modules) to generate the final `report` and send it by email.

        `proc` Template:
        def proc(cargo: Cargo, param1, param2, ...) -> cargo:
          ''' process ....

        # mgd test
        D:/Projects/AdaptaBrasil/Canoa/user_files/uploaded/00212/00212_2026-06-11_ei9358_se_saude_07_08.zip
    """
    for current_module in [first_module, register, unzip, spdata, submit, email]:
        current_module_name = current_module.__name__
        try:
            cargo, next_module_params = _get_next_params(cargo)
            error_code, msg_error, msg_exception, cargo = current_module(cargo, **next_module_params)
            if error_code > 0:
                error_code += flow.error_offset  # here: the message, the log & the DB get the same code
                break
        except Exception as e:
            error_code = process_code + cargo.step if error_code == 0 else ModuleErrorCode.RECEIVE_FILE_EXCEPTION.value + error_code
            msg_exception = _get_msg_exception(e, msg_exception, error_code)
            msg_error = cargo.default_error if is_str_none_or_empty(msg_error) else msg_error
            break

    try:
        if error_code == 0:
            current_module_name = "UserDataFiles.update"
        msg_success = cargo.final.get("msg_success", None)
        if error_code > 0:
            fatal_msg = (
                f"{flow.fatal_start} [{cargo.pd.received_file_name}] raised error code {error_code} in module '{current_module_name}'."
            )
            sidekick.display.fatal(_log(fatal_msg))

        sidekick.display.info(_log(f"Preparing to update the DB record of the {flow.name}"))
        process_ended = now()
        if is_str_none_or_empty(cargo.table_udf_key):
            # check failures (eg crc32 mismatch) end here: no record, only the log
            sidekick.display.info(_log("No DB record was inserted (the process stopped before module 'register')"))
        elif error_code == 0:
            try:
                UserDataFiles.update(cargo.table_udf_key, error_code=0, success_text=msg_success, z_process_end_at=process_ended)
                _updated(0)
            except Exception as e:
                error_code = process_code + 1
                fatal_msg = f"An error occurred while updating the final DB record: [{e}]."
                sidekick.display.fatal(_log(fatal_msg))
        else:
            try:
                UserDataFiles.update(
                    cargo.table_udf_key,
                    error_code=error_code,
                    success_text=msg_success,  # not really success but standard_output
                    # without error, this fields are saved in submit.py & email.py
                    e_unzip_started_at=cargo.unzip_started_at,
                    f_submit_started_at=cargo.submit_started_at,
                    g_report_ready_at=cargo.report_ready_at,
                    h_email_started_at=cargo.email_started_at,
                    z_process_end_at=process_ended,
                    error_msg=("<no error message>" if is_str_none_or_empty(msg_error) else msg_error),
                    error_text=msg_exception,
                )
                _updated(error_code)
            except Exception as e:
                error_code = process_code + 2
                msg_exception = _get_msg_exception(e, msg_exception, error_code)
                sidekick.display.error(_log(msg_exception))

    except Exception as e:
        error_code = process_code + 3
        msg_exception = _get_msg_exception(e, msg_exception, error_code)
        sidekick.display.fatal(_log(msg_exception))

    finally:
        sidekick.display.info(_log(f"The {flow.name} ended with error code [{error_code}]"))
        sidekick.display.restore_process(previous_process)

    return error_code, msg_error, msg_exception, cargo


# eof
