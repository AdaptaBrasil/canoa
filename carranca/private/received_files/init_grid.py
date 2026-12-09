"""
User's Received Files's Management

Grid Initialization

Equipe da Canoa -- 2025
mgd 2025-01-14 & 03-18
"""

# cSpell: ignore samp rqst dnld rprt

from .constants import DOWNLOAD_ZIPFILE, DOWNLOAD_REPORT
from .fetch_users import fetch_user_s
from .fetch_records import fetch_record_s, ALL_USER_RECS

from ...config.FormIcons import FormIcons as fi
from ...common.ups_handler import get_ups_jHtml, AppStumbled
from ...helpers.types_helper import Jinja_Template
from ...helpers.jinja_helper import process_template
from ...helpers.route_helper import get_private_response_data, init_response_vars, MTD_UNEXPECTED_ERROR
from ...common.app_context_vars import app_user
from ...helpers.js_consts_helper import js_ui_dictionary
from ...common.app_error_assistant import ModuleErrorCode
from ...helpers.ui_db_texts_manager import UITextsKeys


def init_grid(for_user: int) -> Jinja_Template:

    jHtml, _, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.RECEIVED_FILES_MGMT)
    try:
        task_code += 1  # 1
        tmpl_ffn, is_get, ui_db_texts = get_private_response_data("receivedFilesMgmt")
        if not is_get:
            raise AppStumbled(MTD_UNEXPECTED_ERROR)
        task_code += 1  # 2
        if app_user.is_power:
            task_code += 1  # 3
            users = fetch_user_s()
            task_code += 1  # 4
            request_user = next((user for user in users if user.id == for_user), None)
            # TODO: if request_user is none Ups!
            task_code += 1  # 5
            users_list = [  # TODO: use user.code
                (  # id, name (files-count), enabled
                    str(user.id),
                    f"{user.user_name} ({user.files_count})",
                    user.user_name != request_user.user_name,
                )
                for user in users
            ]
            users_list.insert(0, ("", ui_db_texts[("noneUser" if len(users_list) == 0 else "selectUser")], True))
            task_code += 1  # 6
            ui_db_texts[UITextsKeys.Form.title] = ui_db_texts[UITextsKeys.Form.title + "Power"].format(request_user.user_name)
            user_id = request_user.id
        else:  # ignore `for_user`
            task_code += 4  # 6
            users_list = []
            user_id = app_user.id  # 2025.11.11 current_user.id

        # TODO check empty received_files
        task_code += 1  # 7
        file_recs, _, _, _, _ = fetch_record_s(ui_db_texts["itemNone"], ALL_USER_RECS, user_id)
        col_names = file_recs[0].keys() if file_recs else []
        task_code += 1  # 8
        js_ui_dict = js_ui_dictionary(ui_db_texts["colMetaInfo"], col_names, task_code)

        task_code += 1  # 9
        js_ui_dict["user_is_power"] = app_user.is_power
        js_ui_dict["dnld_F"] = DOWNLOAD_ZIPFILE
        js_ui_dict["dnld_R"] = DOWNLOAD_REPORT

        task_code += 1  # 10
        js_ui_dict["sel_id"] = "usr-list-id"
        task_code += 1  # 11 611
        jHtml = process_template(
            tmpl_ffn,
            grid_rows=file_recs,  # `grid_rows`: layouts/grid.html.j2 writes the grid's data as `Canoa.grid`
            users_list=users_list,
            fi=fi.with_icon("download_file"),
            **ui_db_texts.data(),
            **js_ui_dict,
        )

    except Exception as e:
        jHtml = get_ups_jHtml("gridException", ui_db_texts, task_code, e)

    return jHtml


# eof
