"""
Validate file: the upload of a file (local or cloud link) to validate
    the user's data (validate_process/process.py, after the form's checks)

Part of Canoa `File Validation` Processes
Equipe da Canoa -- 2024 —— 12.2026
mgd
"""

# cSpell: ignore werkzeug wtforms tmpl urlname upload_file
import html
import mimetypes
from flask import request
from typing import TYPE_CHECKING, Any, List
from markupsafe import Markup
from werkzeug.utils import secure_filename


from .wtforms import ReceiveFileForm
from ..common.Display import Display
from ..common.UIDBTexts import UIDBTexts
from .log_file_download import log_file_link
from ..helpers.py_helper import now, is_str_none_or_empty
from ..common.ups_handler import ups_handler
from ..helpers.file_helper import ensure_folder_exists
from ..helpers.jinja_helper import process_template
from ..helpers.types_helper import Jinja_Template, Usual_Dict, Jinja_Rendered
from ..helpers.route_helper import get_private_response_data, get_form_input_value, init_response_vars
from ..common.app_context_vars import sidekick, app_user
from .received_files.constants import FILE_ORIGIN_CLOUD, FILE_ORIGIN_LOCAL
from ..helpers.js_consts_helper import js_form_sec_check, js_ui_dictionary
from ..helpers.dwnLd_goo_helper import is_gd_url_valid, download_public_google_file
from ..common.app_error_assistant import AppStumbled, ModuleErrorCode
from ..helpers.ui_db_texts_manager import UITextsKeys
from .validate_process.ProcessData import ProcessData
from .validate_process.entry_common import (
    ADMITTED,
    ADMIT_LOCK_ERROR,
    ADMIT_FOLDER_ERROR,
    ADMIT_CLEANUP_ERROR,
    RECEIVE_FILE_DEFAULT_ERROR,
    VALIDATE_PROCESS_SECTION,
    admit,
    new_process_data,
    cleanup_folders,
)

if TYPE_CHECKING:
    from .UserSep import UserSep, UserSepList

# link em gd de test em mgd account https://drive.google.com/file/d/1yn1fAkCQ4Eg1dv0jeV73U6-KETUKVI58/view?usp=sharing


def _do_sep_placeholderOption(fullname: str) -> "UserSep":
    from .SepIconMaker import SepIconMaker, SEP_NO_ICON
    from .sep_icon import do_icon_get_url
    from .UserSep import UserSep

    id_fake = -1
    name_fake = ""
    sep_fake = UserSep(
        id_fake, name_fake, id_fake, name_fake, name_fake, fullname, "", False, SepIconMaker.none_file, do_icon_get_url(SEP_NO_ICON)
    )  # no SEP selected yet
    return sep_fake


def validate_file() -> Jinja_Template:
    # Leave it here, unless you know why you need to change it.
    from .validate_process.process import process

    # [ "IANA-registered standard", "Legacy Windows non-standard MIME", "...and just in case a new one"]
    valid_content_types = f"application/zip,application/x-zip-compressed,{(mimetypes.guess_type("file.zip"))[0]}"
    tmpl_ffn = ""
    fform = ReceiveFileForm()
    jHtml, is_get, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.LEGACY_STYLE)

    # utils
    def _get_template(ui_db_texts: UIDBTexts, error_code: int | None) -> Jinja_Rendered:
        seps: "UserSepList" = []
        if error_code is None:
            # msg is ready, just display
            pass
        elif error_code > 0:
            ui_db_texts.set_value(UITextsKeys.Msg.tech, log_file_link(sidekick.log_filename))
            # OK goes back to this form (not home): the user most likely fixes the file and sends it again
            ui_db_texts.set_value(UITextsKeys.Action.dlg_close, request.path)
        elif not (seps := [sep for sep in app_user.seps]):
            ui_db_texts.set_msg_warn("noSEPassigned")
            seps: "UserSepList" = []
        elif len(seps) > 1:
            # unescape: the option's text is set by JS `textContent` (plain text), the DB text has HTML entities
            sep_placeholder_option = _do_sep_placeholderOption(html.unescape(ui_db_texts.get_str("placeholderOption")))
            seps.insert(0, sep_placeholder_option)

        ui_db_texts.set_value(UITextsKeys.Form.icon_url, seps[0].icon_url if len(seps) > 0 else "")

        seps_list: List[Usual_Dict] = [{"code": sep.code, "fullname": sep.fullname, "icon_url": sep.icon_url} for sep in seps]
        tmpl = process_template(tmpl_ffn, form=fform, seps=seps_list, **ui_db_texts.data(), **js_ui_dictionary())
        return tmpl

    def _log_issue(ui_db_texts: UIDBTexts, msg_type: Display.Kind, error_code: int, msg_id: str, task_code: int, msg_arg: str = "") -> int:
        local_error = ModuleErrorCode.RECEIVE_FILE_ADMIT.value + task_code
        show_code = f"{local_error}" if error_code == 0 else f"{error_code}:{task_code}"
        # UPDATE ui_db_texts
        ui_db_texts.reset_messages()
        match msg_type:
            case Display.Kind.WARN:
                _, msg_arg = ui_db_texts.set_msg_warn(msg_id, (show_code, msg_arg))
            case Display.Kind.ERROR:
                _, msg_arg = ui_db_texts.set_msg_error(msg_id, (show_code, msg_arg))
            case Display.Kind.FATAL:
                _, msg_arg = ui_db_texts.set_msg_fatal(msg_id, (show_code, msg_arg))
            case _:
                _, msg_arg = ui_db_texts.set_msg_info(msg_id, (show_code, msg_arg))

        sidekick.display.type(msg_type, msg_arg)  # type() unescapes the UI text's HTML (eg `n&atilde;o`), the log is plain text
        return local_error

    remove_user_folders = True
    process_locked = False
    pd: ProcessData | None = None
    try:
        tmpl_ffn, is_get, ui_db_texts = get_private_response_data(VALIDATE_PROCESS_SECTION, "receive_file")

        if is_get:
            return _get_template(ui_db_texts, 0)
        elif not is_str_none_or_empty(msg_error_key := js_form_sec_check()):
            # the form's security token is missing, expired or not this user's: error page + logout, as every form
            _, msg_error = ui_db_texts.set_msg_error(msg_error_key)
            raise AppStumbled(msg_error, task_code, True, True)

        received_at = now()
        # Find out what was kind of data was sent: an uploaded file or an URL (download)
        file_obj: Any = request.files[fform.upload_file.name] if len(request.files) > 0 else None
        task_code += 1  # 2
        url_str = get_form_input_value(fform.urlname.name)
        task_code += 1  # 3
        has_file = bool(file_obj and getattr(file_obj, "filename", None))
        task_code += 1  # 4
        has_url = not is_str_none_or_empty(url_str)
        task_code += 1  # 5
        sep_code = get_form_input_value(fform.schema_sep.name)

        # file_data holds a 'str' or an 'obj'
        task_code += 1  # 6
        file_data = url_str if has_url else file_obj

        # Basic file origin check: both, none or bad url
        sep_data = next((sep for sep in app_user.seps if sep.code == sep_code), None)
        if sep_data is None:
            _log_issue(ui_db_texts, Display.Kind.WARN, 0, "receiveFileAdmit_bad_sep", task_code + 1, sep_code)  # 7
            return _get_template(ui_db_texts, 0)
        elif has_file and has_url:
            _log_issue(ui_db_texts, Display.Kind.WARN, 0, "receiveFileAdmit_both", task_code + 2)  # 8
            return _get_template(ui_db_texts, 0)
        elif not (has_file or has_url):
            _log_issue(ui_db_texts, Display.Kind.WARN, 0, "receiveFileAdmit_none", task_code + 3)  # 9
            return _get_template(ui_db_texts, 0)
        elif has_url and is_gd_url_valid(url_str) > 0:
            _log_issue(ui_db_texts, Display.Kind.WARN, 0, "receiveFileAdmit_bad_url", task_code + 4)  # 10
            return _get_template(ui_db_texts, 0)
        elif has_file and file_obj.content_type not in valid_content_types.split(","):
            _log_issue(ui_db_texts, Display.Kind.WARN, 0, "receiveFileAdmit_bad_content_type", task_code + 5)  # 11
            return _get_template(ui_db_texts, 0)

        # Instantiate Process Data helper
        task_code = 14
        validate_process_cfg, pd = new_process_data(FILE_ORIGIN_CLOUD if has_url else FILE_ORIGIN_LOCAL)
        debug_process = validate_process_cfg.debug_process
        remove_user_folders = validate_process_cfg.remove_user_folders

        task_code += 1  # 15
        # the work area: lock folder, lock, [init] cleanup (entry_common.py); the `finally` releases the lock
        process_locked = (admit_status := admit(pd)) == ADMITTED
        if admit_status == ADMIT_FOLDER_ERROR:
            task_code += 1  # 16
            error_code = _log_issue(ui_db_texts, Display.Kind.FATAL, 0, RECEIVE_FILE_DEFAULT_ERROR, task_code)
            return _get_template(ui_db_texts, error_code)
        elif admit_status == ADMIT_LOCK_ERROR:
            task_code += 2  # 17
            _log_issue(ui_db_texts, Display.Kind.FATAL, 0, "receiveFileAdmit_bad_lock", task_code)
            return _get_template(ui_db_texts, 0)
        elif admit_status > 0:  # locked by another request: the remaining minutes
            task_code += 2  # 17
            _log_issue(ui_db_texts, Display.Kind.WARN, 0, "receiveFileAdmit_wait", task_code, str(admit_status))
            ui_db_texts.display_msg_only = True
            return _get_template(ui_db_texts, 0)
        elif admit_status == ADMIT_CLEANUP_ERROR:
            task_code += 3  # 18
            error_code = _log_issue(ui_db_texts, Display.Kind.FATAL, 0, RECEIVE_FILE_DEFAULT_ERROR, task_code)
            return _get_template(ui_db_texts, error_code)
        elif has_file:
            task_code += 4  # 19
            pd.received_original_name = file_obj.filename
        elif not ensure_folder_exists(pd.path.working_folder):
            task_code += 5  # 20
            error_code = _log_issue(ui_db_texts, Display.Kind.FATAL, 0, RECEIVE_FILE_DEFAULT_ERROR, task_code)
            return _get_template(ui_db_texts, error_code)
        else:
            task_code += 6  # 21
            # {0} Placeholder for the actual file name.
            # Ensures pd.working_file_name() has the correct format.
            pd.received_file_name = "{0}"
            download_code, filename, md = download_public_google_file(
                url_str, pd.path.working_folder, pd.working_file_name(), True, debug_process
            )
            if download_code == 0:
                task_code += 1  # 22
                pd.received_original_name = md["name"]
            else:
                sidekick.display.error(f"Download error code {download_code}.")
                # the cloud's file name is escaped by set_msg_*; the DB placeholder is HTML (&lt;...&gt;): Markup
                fn = filename if filename else Markup(ui_db_texts.get_str("receiveFileAdmit_dl_no_name"))
                task_code += 2  # 23
                error_code = _log_issue(ui_db_texts, Display.Kind.FATAL, 0, "receiveFileAdmit_bad_dl", task_code, fn)
                return _get_template(ui_db_texts, error_code)

        pd.received_file_name = secure_filename(pd.received_original_name)
        task_code = 25  # 25
        ve = ui_db_texts["validExtensions"]
        valid_extensions = [".zip"] if is_str_none_or_empty(ve) else ve.lower().split(",")

        task_code += 1  # 26
        error_code, msg_id, _ = process(app_user, sep_data, file_data, pd, received_at, valid_extensions)

        if error_code == 0:
            _, msg = ui_db_texts.set_msg_success("validateFileSuccess", (pd.user_receipt, app_user.email))
            sidekick.display.debug(msg)
        else:
            # {1}: the file's name (eg receiveFileCheck_bad_ext); the other texts process returns ignore it
            _log_issue(ui_db_texts, Display.Kind.FATAL, error_code, msg_id, task_code, pd.received_original_name)

        jHtml = _get_template(ui_db_texts, error_code)
    except Exception as e:
        error_code = _log_issue(ui_db_texts, Display.Kind.FATAL, task_code + 1, "", task_code)
        sidekick.display.fatal(f"{RECEIVE_FILE_DEFAULT_ERROR}: Code {error_code}, Message: {e}.")
        _, msg = ui_db_texts.set_msg_fatal("receiveFileException", task_code)
        _, tmpl_ffn, ui_db_texts = ups_handler(task_code, msg, e)
        jHtml = process_template(tmpl_ffn, **ui_db_texts)
    finally:
        if process_locked:
            cleanup_folders("exit", pd, remove_user_folders, True)

    return jHtml


# eof
