"""
Log Files Grid (power users only)

    Menu Documentos › Ver últimos logs: the newest log files, one row each,
    [Baixar] downloads the active row's log (log_file_download.py).

Equipe da Canoa -- 2026
mgd 2026-12-03
"""

# cSpell: ignore mgmt

import os
from datetime import datetime

from ..config.FormIcons import FormIcons as fi
from .log_file_download import BUG_FILE_NAME, LOG_FILE_NAME
from ..helpers.py_helper import class_to_dict
from ..common.ups_handler import get_ups_jHtml
from ..helpers.uiact_helper import UiActResponseKeys
from ..helpers.jinja_helper import Jinja_Rendered, process_template
from ..helpers.route_helper import get_private_response_data, init_response_vars
from ..common.app_context_vars import sidekick
from ..helpers.js_consts_helper import JS_GRID_COL_META_INFO, js_ui_dictionary
from ..common.app_error_assistant import ModuleErrorCode

# Rows: the newest log files shown (by date)
LOG_FILES_SHOWN = 50
# Size: a log of 2.47 kB or less holds only the start-up lines (nothing happened), it is not shown
LOG_FILE_MIN_SIZE = round(2.47 * 1024)


def get_log_file_grid(active_code: str = "") -> Jinja_Rendered:

    jHtml, is_get, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.LOG_FILE_GRID)
    try:
        task_code += 1  # 1
        tmpl_ffn, is_get, ui_db_texts = get_private_response_data("logFileGrid")

        task_code += 1  # 2
        grid_col_names = ["name", "modified", "size_kb", "in_use"]
        js_ui_dict = js_ui_dictionary(ui_db_texts[JS_GRID_COL_META_INFO], grid_col_names, task_code)

        task_code += 1  # 3

        # only the files named as a log, past the start-up size; the current log always shows, even if small
        # (the app just started); an HTML bug report (eg last-file-with-bugs-usr_2.html, debug only) always shows
        def _is_shown(e: os.DirEntry) -> bool:
            if not e.is_file():
                return False
            elif BUG_FILE_NAME.match(e.name):
                return True
            is_log = LOG_FILE_NAME.match(e.name)
            return bool(is_log) and (e.stat().st_size > LOG_FILE_MIN_SIZE or e.name == sidekick.log_filename)

        folder = sidekick.config.LOG_FILE_PATH
        entries = [e for e in os.scandir(folder) if _is_shown(e)]
        entries.sort(key=lambda e: e.stat().st_mtime, reverse=True)

        task_code += 1  # 4
        rows = [
            {
                "name": e.name,  # also the row's code: [Baixar] posts it to download_log_file
                "modified": sidekick.to_iso_dt(datetime.fromtimestamp(e.stat().st_mtime)),
                "size_kb": round(e.stat().st_size / 1024, 1),
                "in_use": e.name == sidekick.log_filename,  # the app's current log
            }
            for e in entries[:LOG_FILES_SHOWN]
        ]

        task_code += 1  # 5
        jHtml = process_template(
            tmpl_ffn,
            grid_rows=rows,  # `grid_rows`: layouts/grid.html.j2 writes the grid's data as `Canoa.grid`
            cargo_keys=class_to_dict(UiActResponseKeys),
            grid_active_code=active_code,
            fi=fi.with_icon("log_file"),
            **ui_db_texts.data(),
            **js_ui_dict,
        )

    except Exception as e:
        jHtml = get_ups_jHtml("gridException", ui_db_texts, task_code, e)

    return jHtml


# eof
