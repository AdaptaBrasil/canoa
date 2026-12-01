"""
Schema
Grid form Adm

mgd
"""

# cSpell: ignore samp sepsusr usrlist

from typing import List

from ..config.FormIcons import FormIcons as fi
from ..helpers.py_helper import class_to_dict
from ..common.ups_handler import get_ups_jHtml
from ..helpers.uiact_helper import UiActResponseKeys
from ..helpers.jinja_helper import Jinja_Rendered, process_template
from ..helpers.route_helper import MTD_POST, get_private_response_data, init_response_vars
from ..helpers.js_consts_helper import JS_GRID_COL_META_INFO, js_ui_dictionary
from ..common.app_error_assistant import ModuleErrorCode, AppStumbled, HTTP_StatusCode
from ..models.private.schema_grid import SchemaGrid


def get_scm_grid(active_code: str = "") -> Jinja_Rendered:

    jHtml, is_get, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.SCM_GRID)
    try:

        def _scm_data_fetch(col_names: List[str]) -> List[SchemaGrid]:
            scm_rows = SchemaGrid.get_schemas(col_names)
            for record in scm_rows:
                scm_id = record.id
                record.id = SchemaGrid.to_code(scm_id)
            return scm_rows

        task_code += 1  # 1
        tmpl_ffn, is_get, ui_db_texts = get_private_response_data("scmGrid")

        task_code += 1  # 2
        if not is_get:
            _, msg_fatal = ui_db_texts.set_msg_fatal(HTTP_StatusCode.CODE_405.value)
            msg = f"{msg_fatal} (Requested: ${MTD_POST}.)"
            raise AppStumbled(msg, task_code, False, True)

        task_code += 1  # 3
        col_names = ["id", "name", "color", "visible", "sep_v2t"]
        js_ui_dict = js_ui_dictionary(ui_db_texts[JS_GRID_COL_META_INFO], col_names, task_code)

        task_code += 1  # 4
        scm_data = _scm_data_fetch(col_names)

        task_code += 1  # 5
        jHtml = process_template(
            tmpl_ffn,
            grid_rows=scm_data.to_list(),  # `grid_rows`: layouts/grid.html.j2 writes the grid's data as `Canoa.grid`
            cargo_keys=class_to_dict(UiActResponseKeys),
            grid_active_code=active_code,  # the row the grid starts on (eg back from [Editar])
            fi=fi.with_icon("scm"),
            **ui_db_texts.data(),
            **js_ui_dict,
        )

    except Exception as e:
        jHtml = get_ups_jHtml("gridException", ui_db_texts, task_code, e)

    return jHtml


# eof
