"""
Flask's Log interface

Equipe da Canoa -- 2025
mgd 2025-03-14
"""

import logging
from os import path
from flask import Flask
from flask.logging import default_handler
from typing import Tuple

from .file_helper import get_unique_filename, ensure_folder_exists


# ---------------------------------------------------------------------------- #
def do_log_file(
    app: Flask,
    file_folder: str = "",
    min_level: int = logging.INFO,
) -> Tuple[str, str, str]:

    msg_error = ""
    full_name = ""
    s_level = logging._levelToName[logging.NOTSET]

    # https://www.adventuresinmachinelearning.com/flask-logging-the-ultimate-guide-for-developers/
    task = "file_name"
    try:
        file_name = get_unique_filename(f"{app.name}_", ".log")

        task = "file_folder"
        if not ensure_folder_exists(file_folder):
            msg_error = f"Cannot create log's files folder [{file_folder}]."
        else:
            task = "full_name"
            full_name = path.join(file_folder, file_name)

            task = "level"
            s_level = logging._levelToName[min_level]

            task = "handler"
            # one complete file per app start: RotatingFileHandler(maxBytes=10000, backupCount=1) kept only the
            # last ~20 kB of a run, the older lines were overwritten (2026-12-03); the size: .tech-control/claude-mgd-fixes.md, task e
            handler = logging.FileHandler(full_name, encoding="utf-8")
            handler.setLevel(min_level)
            app.logger.addHandler(handler)
            # Flask sets the logger's level only in debug mode; otherwise it is the root's (WARNING)
            # and records below it never reach the handler.
            app.logger.setLevel(min_level)
            # Flask's console handler: keep it at WARNING and above, Display already shows the rest
            default_handler.setLevel(logging.WARNING)
    except Exception as e:
        msg_error = f"Cannot create log's {task}: [{e}]"

    return msg_error, full_name, s_level


# eof
