"""
Tests and confirms that the email and sending functionality
is configured and working correctly.

mgd 2025.10.29 -- 2026.03.20
"""

# cSpell: ignore formdata FlaskForm timestamping

from markupsafe import Markup

from ...config.FormIcons import FormIcons as fi
from ...common.ups_handler import get_ups_jHtml
from ...helpers.jinja_helper import Jinja_Rendered, process_template
from ...helpers.route_helper import get_account_response_data, init_response_vars, private_route, is_method_post
from ...common.app_context_vars import app_user, sidekick
from ...common.app_error_assistant import ModuleErrorCode
from ...helpers.ui_db_texts_manager import UITextsKeys, MSG_DEFAULT


def signout_prompt() -> Jinja_Rendered | None:
    if is_method_post():
        jHtml, _, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.USER_UI_LOGOUT)
        try:
            tmpl_ffn, _, ui_db_texts = get_account_response_data("userUiLogout", "user_prompt")
            task_code += 1
            ui_db_texts.set_msg_prompt("confirm", app_user.name)
            ui_db_texts.set_value(UITextsKeys.Form.size, "frm-size")
            ui_db_texts.set_value(UITextsKeys.Form.post_route, private_route("logout"))
            ui_db_texts.display_msg_only = True
            task_code += 1
            jHtml = process_template(tmpl_ffn, fi=fi.with_icon("signout"), **ui_db_texts.data())

        except Exception as e:
            jHtml = get_ups_jHtml(MSG_DEFAULT, ui_db_texts, task_code, e)

        return jHtml


def cache_flushed_prompt(n: int, dv_previous: str, dv_current: str) -> Jinja_Rendered:
    """
    Informs a power user that the UI-texts cache was just flushed (n entries),
    shown instead of signing out (see routes.py:session_end, ?clear_cache=1).
    One message, a list: the cache and data_validate's version, changed, same or not read (dv_current is "", see DVInfo.read_again).
    """
    jHtml, _, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.USER_UI_LOGOUT)
    try:
        tmpl_ffn, _, ui_db_texts = get_account_response_data("userUiLogout", "user_prompt")
        task_code += 1
        if not dv_current:
            dv_key, dv_args = "dvVersionNotRead", (sidekick.config.APP_REFRESH_DV_INFO_MIN,)
        elif dv_current == dv_previous:
            dv_key, dv_args = "dvVersionSame", (dv_current,)
        else:
            dv_key, dv_args = "dvVersionChanged", (dv_previous, dv_current)
        # a DB text (HTML entities) as a message's argument: Markup, so it isn't escaped again (its own args are)
        dv_item = Markup(ui_db_texts[dv_key]).format(*dv_args)
        set_msg = ui_db_texts.set_msg_info if dv_current else ui_db_texts.set_msg_warn
        set_msg("cacheFlushed", (n, dv_item))
        ui_db_texts.set_value(UITextsKeys.Form.size, "frm-size")
        # This dialog is informational only (no yes/no question), so suppress the
        # section's "Sim" submit button -- unlike signout_prompt(), there's no
        # formSubmitRoute to send it to (that gap was rendering a literal "/False").
        ui_db_texts.set_value(UITextsKeys.Form.btn_submit, "")
        ui_db_texts.display_msg_only = True
        task_code += 1
        jHtml = process_template(tmpl_ffn, fi=fi.with_icon("cache_clear"), **ui_db_texts.data())

    except Exception as e:
        jHtml = get_ups_jHtml(MSG_DEFAULT, ui_db_texts, task_code, e)

    return jHtml
