"""
SEP
Grid form Adm

mgd
"""

# cSpell: ignore samp sepsusr usrlist

from typing import List

from .sep_icon import do_icon_get_url
from ..helpers.py_helper import class_to_dict
from ..common.ups_handler import get_ups_jHtml
from ..helpers.uiact_helper import UiActResponseKeys, UiActResponseProxy
from ..helpers.jinja_helper import Jinja_Rendered, process_template
from ..helpers.route_helper import MTD_POST, get_private_response_data, init_response_vars
from ..common.app_context_vars import app_user
from ..helpers.js_consts_helper import JS_GRID_COL_META_INFO, js_ui_dictionary, js_form_get_sec_msg
from ..common.app_error_assistant import ModuleErrorCode, AppStumbled, HTTP_StatusCode
from ..helpers.ui_db_texts_manager import UITextsKeys
from ..helpers.db_records.DBRecords import DBRecords
from ..models.private.mgmt_seps_user import MgmtSepsUser


def get_sep_grid(active_code: str = "") -> Jinja_Rendered:

    def _sep_data_fetch(col_names: List[str]) -> DBRecords:
        sep_usr_rows = MgmtSepsUser.get_seps_usr(col_names, None if app_user.is_power else app_user.id)
        for sep in sep_usr_rows:
            sep_id = sep.id
            sep.id = MgmtSepsUser.to_code(sep_id)
            sep.icon_file_name = do_icon_get_url(sep.icon_file_name, sep_id)

        return sep_usr_rows

    jHtml, is_get, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.SEP_GRID)
    try:
        task_code += 1  # 1
        tmpl_ffn, is_get, ui_db_texts = get_private_response_data("sepGrid")

        task_code += 1  # 2
        if not is_get and js_form_get_sec_msg() != UiActResponseProxy.show:
            _, msg_fatal = ui_db_texts.set_msg_fatal(HTTP_StatusCode.CODE_405.value)
            msg = f"{msg_fatal} (Requested: ${MTD_POST}.)"
            raise AppStumbled(msg, task_code, False, True)

        task_code += 1  # 3
        col_names = ["id", "icon_file_name", "scm_name", "name", "user_curr", "spd_name", "visible"]
        if not app_user.is_power:
            # non-power users only see their own seps (see _sep_data_fetch below) -- don't
            # also ship every other manager's name to their browser, see project plan for #21
            col_names.remove("user_curr")
        js_ui_dict = js_ui_dictionary(ui_db_texts[JS_GRID_COL_META_INFO], col_names, task_code)

        task_code += 1  # 4
        sep_data = _sep_data_fetch(col_names)

        task_code += 1  # 5
        # TODO sep_data[ start_index ]
        ui_db_texts[UITextsKeys.Form.icon_url] = sep_data[0].icon_file_name if len(sep_data) > 0 else ""

        task_code += 1  # 6
        jHtml = process_template(
            tmpl_ffn,
            grid_rows=sep_data.to_list(),  # `grid_rows`: layouts/grid.html.j2 writes the grid's data as `Canoa.grid`
            cargo_keys=class_to_dict(UiActResponseKeys),
            grid_active_code=active_code,  # the row the grid starts on (eg back from [Editar] or [Ver log])
            **ui_db_texts.data(),
            **js_ui_dict,
        )

    except Exception as e:
        jHtml = get_ups_jHtml("gridException", ui_db_texts, task_code, e)

    return jHtml


# eof
