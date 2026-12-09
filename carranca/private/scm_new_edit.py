"""
SEP Edition

Equipe da Canoa -- 2024
mgd 2024-10-09, 11-12
"""

# cSpell: ignore wtforms ZáàãâéêíóôõúüçÁÀÃÂÉÊÍÓÔÕÚÜÇ_

from wtforms import StringField
from sqlalchemy import func  # func.now() == db-server time

from .wtforms import ScmEdit
from ..config.FormIcons import FormIcons as fi
from ..helpers.py_helper import is_str_none_or_empty
from ..common.ups_handler import get_ups_jHtml
from ..helpers.jinja_helper import process_template
from ..helpers.uiact_helper import UiActResponseProxy
from ..models.private.schema import Schema
from ..common.app_context_vars import app_user
from ..helpers.js_consts_helper import js_form_sec_check
from ..common.app_error_assistant import AppStumbled, ModuleErrorCode, JumpOut
from ..helpers.ui_db_texts_manager import UITextsKeys
from ..helpers.route_helper import (
    get_private_response_data,
    init_response_vars,
    get_form_input_value,
    private_route,
    login_route,
    redirect_to,
    home_route,
)


def do_scm_edit(data: str) -> str:
    """SCM Edit & Insert Form"""

    action, code, row_index = UiActResponseProxy().decode(data)

    if action is not None:  # called from sep_grid
        # TODO use: window.history.back() in JavaScript.
        # back to the grid on this row (save or close); an insert has no code yet, the grid starts on the first row
        active_code = "" if code == UiActResponseProxy.add else code
        process_on_end = private_route("scm_grid", code=UiActResponseProxy().show_on(active_code))
        form_on_close = {UITextsKeys.Action.dlg_close: process_on_end}
    else:  # standard routine
        code = data
        action = None
        process_on_end = login_route()  # default
        form_on_close = {}  # default = login

    is_insert = code == UiActResponseProxy.add
    is_edit = not is_insert

    # edit SEP with ID, is a parameter
    new_scm_id = 0
    scm_id = new_scm_id if is_insert else Schema.to_id(code)

    jHtml, is_get, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.SCM_EDIT)

    tmpl_ffn = ""
    try:
        task_code += 1
        fform = ScmEdit()
        task_code += 1  # 2
        tmpl_ffn, is_get, ui_db_texts = get_private_response_data("scmNewEdit")

        if (scm_row := Schema() if is_insert else Schema.get_row(scm_id)) is None:
            # get the editable row
            # Someone deleted just now?
            _, msg_fatal = ui_db_texts.set_msg_fatal("scmEditNotFound")
            raise JumpOut(msg_fatal, task_code + 1)

        task_code += 1  # 3
        ui_db_texts[UITextsKeys.Form.title] = ui_db_texts[f"formTitle{'New' if is_insert else 'Edit'}"]
        task_code += 1  # 4

        fform.name.render_kw["lang"] = app_user.lang
        fform.name.render_kw["pattern"] = ui_db_texts["nameInputPattern"]
        fform.name.render_kw["title"] = ui_db_texts["nameErrorHint"]

        fform.description.render_kw["lang"] = app_user.lang
        fform.content.render_kw["lang"] = app_user.lang
        fform.title.render_kw["lang"] = app_user.lang

        if is_get and is_insert:
            task_code += 1  # 5
            scm_row.visible = False
            scm_row.color = ui_db_texts["colorDefaultValue"]  # "#00000"  # RR GG BB
        elif is_get and is_edit:
            task_code += 2  # 6
            for field in fform:
                if hasattr(scm_row, field.name):
                    field.data = getattr(scm_row, field.name)
        elif not is_str_none_or_empty(msg_error_key := js_form_sec_check()):
            # a POST without a valid security token (missing, expired or not this user's): error page + logout
            task_code += 3  # 7
            _, msg_error = ui_db_texts.set_msg_error(msg_error_key)
            raise AppStumbled(msg_error, task_code, True, True)
        else:  # is_post
            task_code += 3  # 7

            #  helpers
            def __modified(input, field, is_mod):
                ui_value = get_form_input_value(input.name, None) if input.type == StringField.__name__ else input.data
                _mod = field != ui_value
                if input.data != ui_value:  # TODO, don't change .data
                    input.data = ui_value

                return is_mod or _mod

            def __save_and_go():
                fform.populate_obj(scm_row)
                #  scm_row.visible = scm_row.visible == "y"  # TODO
                scm_row.color = (scm_row.color or "").upper()
                Schema.save(scm_row)
                return redirect_to(process_on_end)

            # TODO make a helper
            form_modified = is_insert
            for field in fform:
                if hasattr(scm_row, field.name):
                    form_modified = __modified(field, getattr(scm_row, field.name), form_modified)

            if is_insert:
                task_code += 1  # 8
                scm_row.ins_by = app_user.id
                return __save_and_go()
            elif form_modified:
                task_code += 2  # 9
                scm_row.edt_by = app_user.id
                scm_row.edt_at = func.now()
                return __save_and_go()
            else:
                task_code += 1  # 10
                return redirect_to(home_route())

        task_code += 12  # ?
        jHtml = process_template(tmpl_ffn, form=fform, fi=fi.with_icon("scm"), **ui_db_texts.data(), **form_on_close)

    except JumpOut:
        # in an extreme case, tmpl_ffn can be empty
        jHtml = process_template(tmpl_ffn, **ui_db_texts.data())

    except Exception as e:
        jHtml = get_ups_jHtml("scmEditException", ui_db_texts, task_code, e)

    return jHtml


# eof
