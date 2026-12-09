"""
Download a Log File (power users only)

    log_file_link: the log's name in a message's tech line, as a link for a power user
    download_log_file: the route's body, sends the file

    see
      carranca/private/spd_download.py

Equipe da Canoa -- 2026
mgd 2026-12-03
"""

# cSpell: ignore mgmt

import re
from os import path
from http import HTTPStatus
from flask import send_file, Response

from ..config.BaseConfig import BaseConfig
from ..common.app_constants import APP_NAME, APP_DOWNLOAD_READY_COOKIE
from ..helpers.route_helper import private_route, init_response_vars
from ..common.abort_handler import abort_handler
from ..common.app_context_vars import sidekick, app_user
from ..common.app_error_assistant import ModuleErrorCode, AppStumbled

# Pattern: helpers/log_helper.py's name, eg Canoa_2026-12-03_c01853.log (6 chars: ms since midnight, base 22).
# Only such a name is accepted: no folders, no `..`, no other file of LOG_FILE_PATH.
LOG_FILE_NAME = re.compile(rf"^{APP_NAME}_\d{{4}}-\d{{2}}-\d{{2}}_[0-9a-z]{{6}}\.log$")
# Pattern: jinja_helper.py's HTML bug report, one per user, eg last-file-with-bugs-usr_2.html ({0} = the user's id)
BUG_FILE_NAME = re.compile("^" + re.escape(BaseConfig.DEBUG_TEMPLATES_HTML_BUGS_FILE_NAME).replace(r"\{0\}", r"\d+") + "$")


def is_downloadable_name(name: str) -> bool:
    """Downloadable: a log or an HTML bug report of LOG_FILE_PATH, by its name only"""
    return bool(LOG_FILE_NAME.match(name) or BUG_FILE_NAME.match(name))


def _is_power_user() -> bool:
    return bool(app_user and app_user.is_power)


def log_file_link(log_file_name: str) -> str:
    """Link: a power user gets the log's name as a download link; everyone else, the plain name (to send to support)"""
    if _is_power_user() and LOG_FILE_NAME.match(log_file_name):
        return f'<a class="alert-link" href="{private_route("log_file", name=log_file_name)}">{log_file_name}</a>'
    return log_file_name


def download_log_file(name: str) -> Response:
    _, _, _, task_code = init_response_vars(ModuleErrorCode.LOG_FILE_DOWNLOAD)

    file_response: Response = ""
    http_status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    try:
        task_code += 1  # 1

        def _raise(msg: str, hsc: int):
            nonlocal http_status_code
            http_status_code = hsc
            raise AppStumbled(msg, task_code, False, True)

        if not _is_power_user():
            task_code += 1  # 2
            _raise("Only an administrator or support can download a log file.", HTTPStatus.FORBIDDEN)
        elif not is_downloadable_name(name):
            task_code += 2  # 3
            _raise("This is not a log file's name.", HTTPStatus.NOT_FOUND)
        elif not path.isfile(ffn := path.join(sidekick.config.LOG_FILE_PATH, name)):
            task_code += 3  # 4
            _raise("The log file was not found.", HTTPStatus.NOT_FOUND)
        else:
            task_code += 4  # 5
            file_response = send_file(ffn, as_attachment=True, download_name=name)
            http_status_code = file_response.status_code
            # the grid's [Baixar] waits for this cookie to hide its sleep veil (canoa.js, as spd_download.py)
            file_response.set_cookie(APP_DOWNLOAD_READY_COOKIE, "1", max_age=30, path="/")

    except Exception as e:
        # logs via ups_handler, then abort()s into the app-wide styled error page (carranca/__init__.py)
        abort_handler(task_code, e, http_status_code)

    return file_response


# eof
