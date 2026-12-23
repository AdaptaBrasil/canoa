"""
Sixth and final step:
    Send an email with the validation report attached, to:
        - a received file (upload or link): the user, cc adm (`report_email_cc`)
        - a stored file (revalidation):
            - debug mode: the user who started it only (never real managers)
            - SEP has a manager: the manager, cc adm
            - SEP has no manager: adm, no cc
            - no manager & no adm: the user who started it
    Debug with `KEEP_REPORT_NO_EMAIL`: no email, the report is copied to the log folder.

Part of Canoa `File Validation` Processes

Equipe da Canoa -- 2024 —— 12.2026
mgd
"""

# cSpell:ignore

import shutil
from os import path
from typing import Any, Tuple

from .Cargo import Next_Cargo, Cargo
from ...helpers.py_helper import is_str_none_or_empty, now_as_text, now
from ...helpers.email_helper import RecipientsDic, RecipientsList, send_email
from ...common.app_context_vars import sidekick
from ...common.app_error_assistant import ModuleErrorCode
from ...models.private.user_data_files import UserDataFiles


def _recipients(cargo: Cargo, proc: str) -> Tuple[str, RecipientsDic]:
    """(greet_name, recipients) of the report email"""
    user = cargo.user
    to_user = RecipientsList(user.email, user.name)
    adm_cc = cargo.validate_process_cfg.report_email_cc
    report_recipient: Any = cargo.report_recipient  # duck-typed: name, email (revalidate_file._Recipient)
    if cargo.pd.file_was_received:
        return user.name, RecipientsDic(to=to_user, cc=adm_cc)
    elif cargo.in_debug_mode:  # never email real managers from a test run
        sidekick.display.warn(f"{proc}Debug mode: the report goes to {user.name}, not to the SEP's manager.")
        return user.name, RecipientsDic(to=to_user)
    elif report_recipient is not None:
        to_manager = RecipientsList(report_recipient.email, report_recipient.name)
        return report_recipient.name, RecipientsDic(to=to_manager, cc=adm_cc)
    elif is_str_none_or_empty(adm_cc):
        sidekick.display.warn(f"{proc}No manager and no adm cc: the report goes to {user.name}.")
        return user.name, RecipientsDic(to=to_user)
    else:
        return user.name, RecipientsDic(to=adm_cc)


def email(cargo: Cargo, user_report_full_name: str) -> Next_Cargo:
    """`cargo.email_texts`: the DB texts section; `cargo.report_recipient`: rv's SEP manager or None"""
    proc = "[email]: "
    what = "validation" if cargo.pd.file_was_received else "revalidation"
    msg_exception = ""
    task_code = 0
    try:
        cargo.email_started_at = now()
        task_code += 1  # 1
        greet_name, recipients = _recipients(cargo, proc)
        email_body_params = {
            "user": greet_name,
            "receipt": cargo.pd.user_receipt,
            "when": now_as_text(),
            "version": cargo.validator_version,
            "sep": cargo.sep_data.fullname,  # a manager can have several SEPs
        }

        task_code += 1  # 2
        if cargo.validate_process_cfg.keep_report_no_email:  # debug only, see ValidateProcessConfig
            stamp = now().strftime("%Y%m%d-%H%M%S")
            local_copy = path.join(sidekick.config.LOG_FILE_PATH, f"report_{stamp}_{path.basename(user_report_full_name)}")
            shutil.copyfile(user_report_full_name, local_copy)
            cargo.report_sent_to = local_copy
            sidekick.display.warn(f"{proc}KEEP_REPORT_NO_EMAIL: no email, the {what} report was copied to [{local_copy}].")
            return cargo.update(0, "uploadFileEmail_failed", "")

        send_email(recipients, cargo.email_texts, email_body_params, user_report_full_name)
        # only the addresses ("email,name" items, ";" separated)
        cargo.report_sent_to = ", ".join(item.split(",")[0].strip() for item in recipients.to.list())
        sidekick.display.info(f"{proc}The {what} report was emailed to [{cargo.report_sent_to}].")

        task_code += 2  # 4
        UserDataFiles.update(cargo.table_udf_key, h_email_started_at=cargo.email_started_at, email_sent=True)
        sidekick.display.info(f"{proc}The email's time and status were saved in the DB record.")
        task_code = 0  # !important
    except Exception as e:
        task_code += 5
        msg_exception = str(e)
        sidekick.display.fatal(f"{proc}There was a problem sending the report email: [{msg_exception}].")

    error_code = 0 if task_code == 0 else ModuleErrorCode.RECEIVE_FILE_EMAIL.value + task_code
    return cargo.update(error_code, "uploadFileEmail_failed", msg_exception)


# eof
