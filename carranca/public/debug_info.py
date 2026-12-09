"""
Debug Info
Debug information

Equipe da Canoa -- 2024
mgd
"""

# cSpell:ignore sqlalchemy
from typing import Dict
from ..config.DynamicConfig import DynamicConfig


def get_debug_info(app, config: DynamicConfig) -> Dict[str, Dict[str, str]]:
    from os import getcwd
    from flask import __version__ as flask_version
    from jinja2 import __version__ as jinja2_version
    from platform import python_version, uname
    from sqlalchemy import __version__ as sqlalchemy_v
    from flask_login import __version__ as flask_login_version
    from ..helpers.py_helper import coalesce, is_str_none_or_empty
    from ..common.app_constants import APP_NAME, APP_VERSION

    """App & and main packages version, by section: {section: {name: value}} (main.py prints it as JSON)"""
    result: Dict[str, Dict[str, str]] = {}
    section: Dict[str, str] = {}
    ml = 0
    vl = 0

    def _section(name):
        nonlocal section
        section = result[name] = {}

    def _add(name, value):
        nonlocal ml, vl  # int, float, bool, str, tuples... are immutables
        ml = len(name) if ml < len(name) else ml
        v = str(value)
        vl = len(v) if vl < len(v) else vl
        section[name] = v

    _section(f"{APP_NAME} Configuration")
    _add("Version", APP_VERSION)
    _add("Mode", config.APP_MODE)
    _add("Debug", config.APP_DEBUGGING)
    _add("Debug Messages", config.APP_DISPLAY_DEBUG_MSG)
    _add("Logging to File", config.LOG_FILE_STATUS)

    _add("Page Compression", config.APP_MINIFY_OFF)
    _add("App path", config.APP_PATH)
    _add("Database address", config.SQLALCHEMY_DATABASE_URI)
    _add("Server 'name'", config.SERVER_ADDRESS)
    _add("External host", coalesce(config.SERVER_EXTERNAL_HOST, "<none: uses the IP>"))
    _add("External address ", coalesce(config.SERVER_EXTERNAL_IP, "<set on demand>"))
    _add("External port", coalesce(config.SERVER_EXTERNAL_PORT, "<none>"))

    _section("Main versions")
    _add("OS", f"{uname().system} v {uname().version} on {uname().node}")
    _add("Python", python_version())
    _add("Flask Login", flask_login_version)
    _add("SQLAlchemy", sqlalchemy_v)
    _add("Jinja2", jinja2_version)
    _add("Flask", flask_version)

    _section("Flask")
    _add("Name", app.name)
    _add("DEBUG", app.debug)
    _add("TESTING", app.testing)
    _add("SECRET_KEY", ("" if is_str_none_or_empty(app.secret_key) else "*" * 11))
    _add("Root Path", app.root_path)
    _add("Template Folder", app.template_folder)
    _add("Static Folder", app.static_folder)
    _add("Current working dir", getcwd())

    # urgente
    # for name, value in result:
    #     kind, v = (
    #         (sidekick.display.Kind.SIMPLE, ": " + value)
    #         if value
    #         else (sidekick.display.Kind.INFO, "_" * vl)
    #     )
    #     sidekick.display.print(kind, f"{name.rjust(ml)}{v}", "", False)

    # max_len_first = max(len(first) for first, _ in tuples)
    # max_len_second = max(len(second) for _, second in tuples)

    return result


# eof
