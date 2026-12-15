"""
*Register a new user*
Part of Public Access Control Processes

Equipe da Canoa -- 2024
mgd
"""

# cSpell:ignore sqlalchemy wtforms Setorista

from ..wtforms import RegisterForm
from ...config.FormIcons import FormIcons as fi
from ...private.RolesAbbr import RolesAbbr
from ...helpers.pw_helper import internal_logout, is_anyone_logged
from ...helpers.py_helper import generate_random, is_str_none_or_empty
from ...models.public.user import User
from ...models.public.role import Role
from ...common.ups_handler import get_ups_jHtml
from ...helpers.jinja_helper import process_template
from ...helpers.email_helper import RecipientsDic, RecipientsList, send_email
from ...helpers.route_helper import (
    get_account_response_data,
    get_form_input_value,
    init_response_vars,
)
from ...common.app_context_vars import sidekick
from ...helpers.js_consts_helper import js_form_sec_check
from ...common.app_error_assistant import ModuleErrorCode

# a new user's role: Setorista, without sectors, until an administrator assigns one (GitHub #103)
NEW_USER_ROLE = RolesAbbr.Setorista


def register():

    jHtml, is_get, ui_db_texts, task_code = init_response_vars(ModuleErrorCode.ACCESS_CONTROL_REGISTER)

    try:
        task_code += 1  # 1
        tmpl_ffn, is_get, ui_db_texts = get_account_response_data("register")
        task_code += 1  # 2
        user_name = "" if is_get else get_form_input_value("username")
        task_code += 1  # 3
        fform = RegisterForm()
        ui_db_texts.set_value("display_footer", "True")

        if is_get and is_anyone_logged():
            internal_logout()
        elif is_get:
            pass
        # else post
        elif User.get_where_name_is(user_name):
            ui_db_texts.set_msg_error("userAlreadyRegistered")
        elif User.get_where_email_is(get_form_input_value("email")):
            ui_db_texts.set_msg_error("emailAlreadyRegistered")
        elif not sidekick.config.DB_len_val_for_pw.check(get_form_input_value("password")):
            ui_db_texts.set_msg_error("invalidPasswordLength", (sidekick.config.DB_len_val_for_pw.min, sidekick.config.DB_len_val_for_pw.max))
        elif not sidekick.config.DB_len_val_for_uname.check(user_name):
            ui_db_texts.set_msg_error("invalidUserName", (sidekick.config.DB_len_val_for_uname.min, sidekick.config.DB_len_val_for_uname.max))
        elif not is_str_none_or_empty(msg_error_key := js_form_sec_check(expect_authenticated=False)):
            ui_db_texts.set_msg_error(msg_error_key)
        else:
            email_sent = False
            task_code += 1  # 4
            if len(role_rows := Role.get_rows(["id"], Role.abbr == NEW_USER_ROLE.value)) != 1:
                raise Exception(f"The new user's role [{NEW_USER_ROLE.value}] was not found in the table roles.")
            # new_user_rec = User(**request.form)
            # only the form's fields, cleaned as login reads them: `request.form` also carries any field
            #   a crafted request adds (eg id_role, debug), and User.__init__ sets them all (2026-12-15)
            new_user_rec = User(
                username=user_name,
                email=get_form_input_value("email"),
                password=get_form_input_value("password"),
            )
            new_user_rec.id_role = role_rows[0].id
            task_code += 1  # 5
            # Refs GH #1: welcome e-mail with a token for email confirmation.
            token = generate_random(sidekick.config.EMAIL_VERIFY_TOKEN_DIGIT_COUNT)
            task_code += 1  # 6
            new_user_rec.verify_email_token = str(token)
            task_code += 1  # 7
            # fresh: read again inside the session, so the e-mail below can still read the record's fields;
            #   after the commit they expire, and the session is closed (2026-12-15, code 128)
            User.set_row(new_user_rec, return_fresh_row=True)
            ui_db_texts.set_msg_success("welcome")
            ui_db_texts.set_value("display_footer", "False")

            # same mechanism as password_recovery.py: subject/content/text live in the
            # already-loaded "register" ui_items section, DB-driven like every other UI text.
            task_code += 1  # 8
            try:
                recipients = RecipientsDic(RecipientsList(new_user_rec.email, user_name))
                email_vars = {
                    "user": user_name,
                    "token": token,
                    "expires": sidekick.config.EMAIL_VERIFY_TOKEN_EXPIRES_HOURS,
                }
                email_sent = send_email(recipients, ui_db_texts.section, email_vars)
            except Exception as email_err:
                email_sent = False
                sidekick.display.error(f"Welcome email failed for {new_user_rec.email}: {email_err}")

            if email_sent:
                ui_db_texts.set_msg_success("welcome_and_verify" if email_sent else "welcome")
            else:
                # the last code of this module (120..129): the e-mail's own try catches and logs its failures
                task_code += 1  # 9
                ui_db_texts.set_msg_success("welcome")
                new_user_rec.verify_email_token = None
                User.set_row(new_user_rec)

        jHtml = process_template(tmpl_ffn, form=fform, fi=fi.with_icon("register"), **ui_db_texts.data())

    except Exception as e:
        jHtml = get_ups_jHtml("registerException", ui_db_texts, task_code, e)

    return jHtml


# eof
