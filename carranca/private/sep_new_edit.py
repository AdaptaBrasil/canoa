"""
SEP Edition

Equipe da Canoa -- 2024
mgd 2024-10-09, 11-12
mgd 2025-08-19--22  allow edit manager
mgd 2025-11-19 several fixes + refactor -> sep_form_data, sep_icon_data

status
"""

# cSpell: ignore wtforms werkzeug sepsusr usrlist scms nsert


from flask import request
from typing import Tuple, cast
from sqlalchemy import func  # func.now() == server time
from werkzeug.utils import secure_filename

from .wtforms import SepEdit, SepNew, EmptyForm
from .sep_icon import icon_refresh
from .SepIconMaker import SepIconMaker
from .sep_icon_data import get_icon_data, IconData
from .sep_form_data import get_sep_data, SepEditMode, NoManager, SCHEMA_LIST_KEY
from ..private.UserSep import UserSep
from ..config.FormIcons import FormIcons as fi
from ..helpers.py_helper import is_str_none_or_empty, to_int
from ..common.ups_handler import get_ups_jHtml
from ..helpers.user_helper import get_batch_code
from ..helpers.types_helper import Choices
from ..helpers.uiact_helper import UiActResponseProxy
from ..helpers.jinja_helper import process_template
from ..common.app_context_vars import app_user
from ..helpers.js_consts_helper import js_form_sec_check
from ..common.app_error_assistant import ModuleErrorCode, AppStumbled, JumpOut
from ..models.private.spatial_data_file import SpatialDataFile
from ..helpers.route_helper import (
    get_private_response_data,
    init_response_vars,
    get_form_input_value,
    private_route,
    login_route,
    redirect_to,
)
from ..helpers.ui_db_texts_manager import UITextsKeys


def do_sep_edit(data: str) -> str:
    """SEP Edit & Insert Form"""
    from ..models.private.sep import Sep

    SVG_MIME = "image/svg+xml"

    action, code, row_index = UiActResponseProxy().decode(data)

    if action is not None:  # called from sep_grid
        # TODO use: window.history.back() in JavaScript.
        # back to the grid on this row (save or close); an insert has no code yet, the grid starts on the first row
        active_code = "" if code == UiActResponseProxy.add else code
        process_on_end = private_route("sep_grid", code=UiActResponseProxy().show_on(active_code))
        form_on_close = {UITextsKeys.Action.dlg_close: process_on_end}
    else:  # standard routine
        code = data
        action = None
        process_on_end = login_route()  # default
        form_on_close = {}  # default = login

    editMode = SepEditMode.NONE
    edit_full_or_ins = True
    if code == UiActResponseProxy.add:
        editMode = SepEditMode.INSERT
    elif app_user.is_power:  #  and is_edit
        editMode = SepEditMode.FULL_EDIT
    else:
        # normal user` can only edit description & icon  fields
        # manager field is hidden, scm & name fields are disabled
        editMode = SepEditMode.SIMPLE_EDIT
        edit_full_or_ins = False

    # edit SEP with ID, is a parameter
    new_sep_id = 0
    sep_id = new_sep_id if (editMode == SepEditMode.INSERT) else UserSep.to_id(code)
    if sep_id is None or sep_id < 0:
        return redirect_to(process_on_end)

    fform = EmptyForm()
    jHtml, is_get, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.SEP_EDIT)
    tmpl_ffn = ""

    # &#8209 is a `nobreak-hyphen`, &hyphen does not work.
    sep_fullname = f"SPC&#8209;{code}"
    try:
        no_manager = NoManager()

        def _init_icon_data(form: SepNew | SepEdit) -> IconData:
            icon_data = IconData()
            icon_data.storage = request.files.get(form.icon_file.name, None)
            icon_data.sent = bool(icon_data.storage and icon_data.storage.filename)
            if icon_data.sent:
                icon_data.is_svg = icon_data.storage.content_type.startswith(SVG_MIME)
                icon_data.file_name = icon_data.storage.filename
            return icon_data

        def _was_form_sep_modified(sep_row: Sep, form: SepNew | SepEdit) -> Tuple[bool, bool, str, int, int, int | None]:
            if is_get:
                return (False, False, "", -1, -1, None)

            id_manager, frm_id_schema, frm_sep_name = (None, 0, "")
            # spd_name is editable in both SepNew and SepEdit (see wtforms.py) -- every
            # user may assign a spd to `their` sep (Refs #50), so read it unconditionally
            id_spd = to_int(form.spd_name.data)
            frm_id_spd = id_spd if id_spd > 0 else None

            if edit_full_or_ins:
                frm_id_manager = cast(int, form.manager_list.data)
                id_manager = None if (frm_id_manager == no_manager.id) else frm_id_manager
                frm_id_schema = cast(int, form.schema_list.data)
                frm_visible = cast(bool, form.visible.data)
                frm_sep_name = get_form_input_value(form.sep_name.name, [Sep.scm_sep])
                frm_description = get_form_input_value(form.description.name)
            else:
                frm_visible = cast(bool, form.visible.data)
                frm_description = get_form_input_value(form.description.name)
                frm_sep_name = sep_row.name

            match editMode:
                case SepEditMode.INSERT:
                    form_modified = True
                    sep_modified = True
                case SepEditMode.SIMPLE_EDIT:
                    form_modified = (
                        (frm_visible != sep_row.visible)
                        or (frm_description != sep_row.description)
                        or (frm_id_spd != sep_row.id_spd)
                    )
                    sep_modified = False
                case SepEditMode.FULL_EDIT:
                    form_modified = (
                        ((id_manager or sep_row.users_id) and (id_manager != sep_row.users_id))
                        or (frm_id_spd != sep_row.id_spd)
                        or (frm_id_schema != sep_row.id_schema)
                        or (frm_visible != sep_row.visible)
                        or (frm_sep_name != sep_row.name)
                        or (frm_description != sep_row.description)
                    )
                    sep_modified = frm_sep_name != sep_row.name

            # remove spaces & '/' (scm_sep) so the user see its modified values (see get_input_text)
            form.description.data = frm_description
            form.sep_name.data = frm_sep_name
            return form_modified, sep_modified, frm_sep_name, frm_id_schema, id_manager, frm_id_spd

        def _check_if_icon_is_repeated(sep_id: int, icon_crc: int):
            if msg_repeated := Sep.icon_exist_sep(sep_id, icon_crc) if icon_crc else "":
                ui_db_texts.set_msg_error("sepIconRepeated", msg_repeated)
            return

        task_code += 1  # 1
        tmpl_ffn, is_get, ui_db_texts = get_private_response_data("sepNewEdit")
        if True:  # is_get prepare ui_db_texts & insert & edit form
            no_manager = NoManager(name=ui_db_texts["mng_placeholderOption"])

            ui_db_texts["formForNew"] = edit_full_or_ins
            ui_db_texts[UITextsKeys.Form.title] = ui_db_texts[f"formTitle{('New' if editMode == SepEditMode.INSERT else 'Edit')}"]
            task_code += 1  # 2
            fform = SepNew() if edit_full_or_ins else SepEdit()
            # Personalized template for this user (see tmpl_form.sep_name for more info):
            input_disabled = not app_user.is_power
            fform.sep_name.render_kw["disabled"] = input_disabled
            fform.sep_name.render_kw["required"] = not input_disabled
            fform.sep_name.render_kw["lang"] = app_user.lang
            fform.description.render_kw["lang"] = app_user.lang
            # 2026.05
            _choices: Choices = SpatialDataFile.get_rows(["id", "spd_name", "features_count"], None, "spd_name_lower")
            first_item = [("", "(nenhum)")]  # TODO
            fform.spd_name.choices: Choices = first_item + [(r.id, f"{r.spd_name} ({r.features_count} objetos)") for r in _choices]

        task_code += 1  # 3
        sep_row, ui_select_lists, sep_fullname = get_sep_data(task_code, editMode, no_manager, ui_db_texts, fform, sep_id, sep_fullname)

        task_code = ModuleErrorCode.SEP_EDIT.value + 10  # 510
        icon_data = _init_icon_data(fform)
        form_modified, sep_modified, sep_name, id_schema, id_manager, id_spd = _was_form_sep_modified(sep_row, fform)
        if is_get:
            task_code += 1
            if sep_id and sep_row.icon_crc:
                _check_if_icon_is_repeated(sep_id, sep_row.icon_crc)

            task_code += 1
        elif not (form_modified or icon_data.sent):
            return redirect_to(process_on_end)
        elif not is_str_none_or_empty(msg_error_key := js_form_sec_check()):
            task_code += 2
            _, msg_error = ui_db_texts.set_msg_error(msg_error_key)
            raise AppStumbled(msg_error, task_code, True, True)
        elif (
            scm_name := (
                next((scm["name"] for scm in ui_select_lists[SCHEMA_LIST_KEY] if scm["id"] == id_schema), "?") if edit_full_or_ins else ""
            )
        ) is None:
            # should never happen, is used to keep the if's one level indentation
            raise AppStumbled(f"Schema with id {id_schema} was not found.", task_code + 3)
        elif sep_modified and Sep.full_name_exists(id_schema, sep_name):
            _, msg_error = ui_db_texts.set_msg_error("sepNameRepeated", (scm_name, sep_name))
            raise Exception(msg_error)
        elif (icon_data := get_icon_data(sep_row, icon_data)).error_code > 0:
            # msg {ext} [{hint}-{code}]
            _, msg_error = ui_db_texts.set_msg_error(
                "sepInvalidFormat", (SepIconMaker.ext, icon_data.error_hint, icon_data.error_code)
            )
            raise Exception(msg_error)

        elif not (form_modified or icon_data.ready):
            ui_db_texts.set_msg_warn("dataUnmodified")
            ui_db_texts.display_msg_only = True

        else:
            task_code += 1  # 511
            sep_row.name = sep_name
            frm_visible = cast(bool, fform.visible.data)
            visible_changed = (editMode != SepEditMode.INSERT) and (frm_visible != sep_row.visible)
            sep_row.visible = frm_visible
            sep_row.description = get_form_input_value(fform.description.name)
            sep_row.id_spd = id_spd
            batch_code = get_batch_code()

            if editMode == SepEditMode.INSERT:
                icon_old_file_name = ""
                sep_row.id = None
                sep_row.visible = True
                sep_row.id_schema = id_schema
                sep_row.ins_by = app_user.id
            else:
                icon_old_file_name: str = sep_row.icon_file_name
                sep_row.edt_by = app_user.id
                sep_row.edt_at = func.now()

            if edit_full_or_ins:
                task_code += 1  # 512
                # we need `sep_fullname`` in case of error (see except)
                sep_fullname = Sep.get_fullname(scm_name, sep_row.name)
                sep_row.users_id = id_manager
                sep_row.id_spd = id_spd

            if schema_changed := ((editMode == SepEditMode.FULL_EDIT) and (id_schema != sep_row.id_schema)):
                sep_row.id_schema = id_schema

            icon_new_file_name = ""
            if fresh_icon := icon_data.ready:
                task_code += 4  # 516
                sep_row.icon_svg = icon_data.content
                sep_row.icon_crc = icon_data.crc
                sep_row.icon_file_name = f"{batch_code}-{icon_data.crc:04x}_sep.{SepIconMaker.ext}"
                sep_row.icon_uploaded_at = func.now()
                sep_row.icon_original_name = secure_filename(icon_data.file_name)
                sep_row.ico_by = app_user.id
                sep_row.ico_at = func.now()
                sep_row.icon_version = to_int(sep_row.icon_version, 0) + 1
                ui_db_texts[UITextsKeys.Form.icon_url] = SepIconMaker.get_url(sep_row.icon_file_name)
                icon_new_file_name = sep_row.icon_file_name

            icon_crc = sep_row.icon_crc
            if (sep_id := Sep.save(sep_row, schema_changed, visible_changed, batch_code)) >= 0:  # :——
                task_code += 5  # 517
                msg_key = "sepSuccessNew" if editMode == SepEditMode.INSERT else "sepSuccessEdit"
                ui_db_texts.set_msg_success(msg_key, sep_fullname)
                _check_if_icon_is_repeated(sep_id, icon_crc)

                if fresh_icon:  # after post, refresh the icon file on disk
                    icon_refresh(icon_old_file_name, icon_new_file_name, sep_id)

            else:  # :——(
                task_code += 6  # 19
                item = f"sepFailed{'Edit' if editMode == SepEditMode.SIMPLE_EDIT else 'New'}"
                ui_db_texts.set_msg_fatal(item, (sep_fullname, task_code))

        jHtml = process_template(tmpl_ffn, form=fform, fi=fi.with_icon("sep"), **ui_db_texts.data(), **ui_select_lists, **form_on_close)

    except JumpOut:
        jHtml = process_template(tmpl_ffn, **ui_db_texts.data())

    except Exception as e:
        jHtml = get_ups_jHtml("sepEditException", ui_db_texts, task_code, e, sep_fullname)

    return jHtml


# eof
