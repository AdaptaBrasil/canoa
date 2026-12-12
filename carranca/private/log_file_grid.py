"""
Log Files Grid (power users only)

    Menu Documentos › Ver últimos logs: the newest log files, one row each,
    [Baixar] downloads the active row's log (log_file_download.py).

Equipe da Canoa -- 2026
mgd 2026-12-03
"""

# cSpell: ignore mgmt

import os
from datetime import date, datetime
from markupsafe import Markup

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


def _started_on(e: os.DirEntry) -> date:
    """
    The day a log file was started, from its name (eg Canoa_2026-12-09_8cj5d7.log -> 2026-12-09).
    Linux has no 'easy' creation date: os.stat gives the last write (st_mtime) and the last metadata change
    (st_ctime, the creation only on Windows), and a log is written for as long as the app runs (weeks on the VM).
    Any other file (eg an HTML bug report): its last write.
    """
    if LOG_FILE_NAME.match(e.name):
        return date.fromisoformat(e.name.split("_")[1])
    return date.fromtimestamp(e.stat().st_mtime)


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
        all_files = [e for e in os.scandir(folder) if e.is_file()]
        entries = [e for e in all_files if _is_shown(e)]
        entries.sort(key=lambda e: e.stat().st_mtime, reverse=True)

        # folder summary above the grid, a list: every file of the folder, the grid's rule (the newest LOG_FILES_SHOWN past
        # LOG_FILE_MIN_SIZE) and, when any, the HTML bug reports; an info msg keeps the grid visible.
        # Numbers in pt-BR: decimal comma, the date by the locale (%x)
        if all_files:
            total_kb = sum(e.stat().st_size for e in all_files) / 1024
            oldest = min(_started_on(e) for e in all_files)
            bug_files = sum(1 for e in all_files if BUG_FILE_NAME.match(e.name))
            # a DB text (HTML, an <li>) as a message's argument: Markup, so set_msg_info does not escape it
            bugs_item = Markup(ui_db_texts.format("logFolderBugs", bug_files)) if bug_files > 0 else ""
            ui_db_texts.set_msg_info(
                "logFolderInfo",
                (
                    str(len(all_files)),
                    f"{total_kb:.1f}".replace(".", ","),
                    oldest.strftime("%x"),
                    str(min(len(entries), LOG_FILES_SHOWN)),  # the grid's rows (entries[:LOG_FILES_SHOWN] below)
                    f"{LOG_FILE_MIN_SIZE / 1024:.2f}".replace(".", ","),
                    bugs_item,
                ),
            )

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
