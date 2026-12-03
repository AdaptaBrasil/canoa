"""
*ups_handler*

    Handles exceptions and errors by displaying an HTML page.

Displays a html page to the user with
relevant information about the error.

    Ups Files
    ---------
    /common/ups_handler.py
    /static/icons/ups_handler.svg
    /templates/home/ups_page.html.j2

TODO
It logs the error and sends an e-mail to the admin.

Equipe da Canoa -- 2025
mgd 2025-03-05
"""

# cSpell:ignore

import html
import inspect
import os
from typing import Tuple, Any

from flask import current_app

from .UIDBTexts import UIDBTexts
from ..helpers.py_helper import is_str_none_or_empty
from ..helpers.pw_helper import internal_logout, is_anyone_logged
from ..helpers.html_helper import icon_url, icon_svg_inline
from ..helpers.jinja_helper import process_template
from ..helpers.types_helper import Template_File_Full_Name, Jinja_Rendered, DB_Texts_Args
from ..helpers.route_helper import get_tmpl_full_file_name
from ..config.local_ui_texts import AuxTexts, local_ui_texts, local_form_texts
from ..helpers.ui_db_texts_manager import get_section
from .app_error_assistant import AppStumbled
from ..helpers.ui_db_texts_manager import DB_Texts, UITextsKeys


def get_ups_jHtml(
    ui_item_error_key: str, ui_db_texts: UIDBTexts, task_code: int, e: Exception | None = None, args: DB_Texts_Args = None
) -> Jinja_Rendered:
    # Claude
    # TO FIX: 2026.04.01
    _args = (task_code,) + (args if isinstance(args, tuple) else (args,) if args is not None else ())
    _, msg = ui_db_texts.set_msg_fatal(ui_item_error_key, _args)
    _, tmpl_ffn, ui_texts = ups_handler(task_code, msg, e)
    jHtml = process_template(tmpl_ffn, **ui_texts)

    return jHtml


def ups_handler(
    error_code: int, user_msg: str, e: Exception | None = None, logout: bool = False
) -> Tuple[dict, Template_File_Full_Name, DB_Texts]:
    from .app_context_vars import app_user, sidekick

    try:
        ui_texts = get_section(f"Ups-{error_code}")
    except:
        ui_texts = local_ui_texts(UITextsKeys.Fatal.no_db_conn)

    def _get_tech_msg():
        tech_msg = getattr(e, "tech_info", "")
        from ..private.log_file_download import log_file_link  # here: common/ must not import private/ at load time

        return tech_msg if tech_msg else local_ui_texts(AuxTexts.section)[AuxTexts.techIntro].format(log_file_link(sidekick.log_filename))

    tech_msg = ""
    error_msg = ""
    if not e:
        error_msg = ""  # no error, just a message for the user
    elif isinstance(e, AppStumbled):
        error_code = e.error_code
        # Avoid double-showing the same failure: when a proper user_msg already exists
        # (e.g. via get_ups_jHtml's set_msg_fatal), e.msg is usually just an internal
        # step-tag (see db_helper.py's "Evaluating the SQL request." etc) -- skip it for
        # regular users. Power users (admin + support) still see it.
        show_internal_msg = is_str_none_or_empty(user_msg) or (app_user and app_user.is_power)
        error_msg = e.msg if show_internal_msg else ""
        logout = e.logout
        tech_msg = _get_tech_msg()
    elif app_user.is_power if app_user else False:
        error_msg = html.escape(str(e))
        tech_msg = _get_tech_msg()
    else:  # common user with error: display user_msg & log_filename
        tech_msg = _get_tech_msg()

    # Get the name of the caller function
    caller_function = inspect.stack()[1].function

    # default texts that can be use in the form (see ups_page)
    context_texts: dict[str, str | int | bool] = {
        UITextsKeys.Msg.tech: tech_msg,
        UITextsKeys.Msg.warn: user_msg,
        UITextsKeys.Msg.error: error_msg,
        UITextsKeys.Msg.display_msg_only: True,
        UITextsKeys.Fatal.code: error_code,
        UITextsKeys.Fatal.where: caller_function,
        UITextsKeys.Fatal.http_code: "500",
    }

    def _should_update(key: str, value: Any) -> bool:
        return not is_str_none_or_empty(value) and (key not in ui_texts or is_str_none_or_empty(ui_texts.get(key)))

    # Add `context_texts` if the key is missing from ui_texts or its value is empty.
    for key, value in context_texts.items():
        if _should_update(key, value):
            ui_texts[key] = value

    # Add `local_form_texts` if the key is missing or its value is empty.
    for key, value in local_form_texts().items():
        if _should_update(key, value):
            ui_texts[key] = value

    # set the url for the icon IF a file name exists
    icon_file_name = ui_texts.get(UITextsKeys.Form.icon_file)
    if icon_file_name and not ui_texts.get(UITextsKeys.Form.icon_url):
        ui_texts[UITextsKeys.Form.icon_url] = icon_url(icon_file_name)
        if icon_file_name.lower().endswith(".svg"):
            svg_path = os.path.join(current_app.static_folder, "icons", icon_file_name)
            svg_content = icon_svg_inline(svg_path)
            if svg_content:
                ui_texts["iconSvgContent"] = svg_content

    # before logout
    sidekick.display.error(str(e))
    sidekick.display.fatal(error_msg)

    # TODO: send email
    if logout and is_anyone_logged():
        internal_logout()
    ups_tmpl_file_name = get_tmpl_full_file_name("ups_page", "home")

    return {}, ups_tmpl_file_name, ui_texts


# eof
