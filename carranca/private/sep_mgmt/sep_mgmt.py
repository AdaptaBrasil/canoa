"""
SEP Management and User assignment
    Main module

"""

# cSpell: ignore samp sepsusr usrlist

import json
from flask import request
from typing import Tuple, List, Dict, cast

from ...models.public.user import User
from ...models.private.mgmt_seps_user import MgmtSepsUser

from ..sep_icon import do_icon_get_url
from ..SepIconMaker import SepIconMaker

from ...common.UIDBTexts import UIDBTexts
from ...common.ups_handler import ups_handler
from ...common.app_error_assistant import ModuleErrorCode, AppStumbled
from ...helpers.py_helper import is_str_none_or_empty, class_to_dict
from ...common.ups_handler import get_ups_jHtml
from ...common.app_context_vars import sidekick
from ...helpers.user_helper import get_batch_code
from ...helpers.jinja_helper import process_template
from ...helpers.types_helper import Sep_Mgmt_Return, Cargo_List
from ...helpers.route_helper import get_private_response_data, init_response_vars
from ...helpers.js_consts_helper import (
    js_form_sec_check,
    js_ui_dictionary,
    JS_FORM_CARGO_ID,
    JS_GRID_COL_META_INFO,
)
from ...helpers.ui_db_texts_manager import UITextsKeys
from ...helpers.db_records.DBRecords import DBRecords, ListOfDBRecords

from .save_to_db import save_data
from .sep_mgmt_notify import mgmt_notify
from .keys_values import SepMgmtGridCols, CargoKeys


def sep_mgmt() -> str:

    sep_data: ListOfDBRecords = []
    user_list = []
    msg_error_save_and_email: str = ""
    jHtml, is_get, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.SEP_MGMT)

    try:
        task_code += 1  # 1
        tmpl_ffn, is_get, ui_db_texts = get_private_response_data("sepMgmt")

        task_code += 1  # 2
        ui_db_texts[UITextsKeys.Form.icon_url] = SepIconMaker.get_url(SepIconMaker.none_file)

        task_code += 1  # 3
        col_names: List[str] = list(class_to_dict(SepMgmtGridCols).values())
        js_ui_dict = js_ui_dictionary(ui_db_texts[JS_GRID_COL_META_INFO], col_names, task_code)

        sep_data: ListOfDBRecords = []
        item_none = ui_db_texts["itemNone"]
        item_none = "(None)" if is_str_none_or_empty(item_none) else item_none
        if is_get:
            task_code += 1  # 4
            sep_data, user_list = _sep_data_fetch(item_none, col_names)
        elif not is_str_none_or_empty(msg := js_form_sec_check()):
            task_code += 2  # 5
            _, msg = ui_db_texts.set_msg_error(msg)
            raise AppStumbled(msg, task_code, True, True)
        elif is_str_none_or_empty(cast(str, request.form.get(JS_FORM_CARGO_ID))):
            # POST with no cargo -- eg. the [Voltar] button on sep_log_grid coming back here: just redisplay the grid
            task_code += 1  # 6
            sep_data, user_list = _sep_data_fetch(item_none, col_names)
        else:
            task_code += 3  # 6
            txt_response = cast(str, request.form.get(JS_FORM_CARGO_ID))
            json_response: Dict[str, str] = json.loads(txt_response)
            msg_success, msg_error_save_and_email, task_code = _save_and_email(json_response, ui_db_texts, task_code)
            sep_data, user_list = _sep_data_fetch(item_none, col_names)

            task_code += 1  # ?
            if is_str_none_or_empty(msg_error_save_and_email):
                ui_db_texts[UITextsKeys.Msg.success] = msg_success
                ui_db_texts.display_msg_only = False  # the success shows above the refreshed grid
            elif not is_str_none_or_empty(msg_error_save_and_email):
                ui_db_texts[UITextsKeys.Msg.error] = msg_error_save_and_email

        jHtml = process_template(
            tmpl_ffn,
            grid_rows=sep_data.to_list(),  # `grid_rows`: layouts/grid.html.j2 writes the grid's data as `Canoa.grid`
            user_list=user_list,
            # `save_keys`, not `cargo_keys`: the layout's cargo is for the grids that post their active row
            save_keys=class_to_dict(CargoKeys),
            grid_cols=class_to_dict(SepMgmtGridCols),  # sep_mgmt.js finds its columns by name
            **ui_db_texts.data(),
            **js_ui_dict,
        )

    except AppStumbled as e:
        _, tmpl_ffn, ui_texts = ups_handler(task_code, "", e)
        jHtml = process_template(tmpl_ffn, **ui_texts)

    except Exception as e:
        jHtml = get_ups_jHtml("gridException", ui_db_texts, task_code, e)

    return jHtml


def _sep_data_fetch(_item_none: str, col_names: List[str]) -> Tuple[DBRecords, List[str]]:

    sep_usr_rows = MgmtSepsUser.get_seps_usr(col_names)
    for record in sep_usr_rows:
        record.user_curr = _item_none if record.user_curr is None else record.user_curr
        record.user_new = record.user_curr
        record.icon_file_name = do_icon_get_url(record.icon_file_name)  # this is file_name
        record.sep_code = MgmtSepsUser.to_code(record.id)  # for the [Ver Log] button, see sep_mgmt.js
        record.assigned_at = sidekick.to_iso_dt(record.assigned_at)

    user_rows = User.get_all_users(User.disabled == False)
    users_list = [user.username for user in user_rows]

    return sep_usr_rows, users_list


def _save_and_email(grid_response: Cargo_List, ui_db_texts: UIDBTexts, task_code: int) -> Sep_Mgmt_Return:
    """Saves data & sends emails"""

    task_code += 1
    batch_code = get_batch_code()
    msg_success_save, msg_error, task_code = save_data(grid_response, batch_code, ui_db_texts, task_code)
    if not is_str_none_or_empty(msg_error):
        return "", msg_error, task_code

    task_code += 1  # 567
    msg_success_email, msg_error, task_code = mgmt_notify(batch_code, ui_db_texts, task_code)
    if not is_str_none_or_empty(msg_error):
        return "", msg_error, task_code

    msg_success = f"{msg_success_save} {msg_success_email}".strip()
    return msg_success, "", task_code


# eof
