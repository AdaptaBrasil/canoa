"""
Package/__init__.py
`This file is executed by the Python interpreter on startup, once`

Equipe da Canoa -- 2024
mgd

"""

# cSpell:ignore app_name sqlalchemy sessionmaker autoflush gethostname connstr juser scms gcfg uidbtexts fromjson errorhandler

# ============================================================================ #
from flask_mail import Mail
from flask_login import LoginManager
from sqlalchemy.orm import scoped_session

from typing import cast, Dict, List
from .common.Sidekick import Sidekick
from .helpers.py_helper import OS_IS_LINUX
from .helpers.types_helper import UI_Texts_Cache
from .helpers.dv_version_helper import DVInfo

# App Global variables:
global_sidekick: Sidekick
global_login_manager: LoginManager
global_sqlalchemy_scoped_session: scoped_session
global_ui_texts_cache: UI_Texts_Cache = {}
global_dv_info = DVInfo()  # data_validate's version, filled in place by a thread (see dv_version_helper.py)

"""
'scoped' refers to the management of SQLAlchemy `Session` objects within a specific scope,
such as a thread or a request in a web application. The `scoped_session` class provides
a way to ensure that each thread or request gets its own session, which is isolated from
sessions used by other threads or requests.

The main advantage of using `scoped_session` is that it simplifies session management in
multi-threaded or multi-request environments by automatically handling the creation
and removal of sessions based on the current scope.
"""

# Module variable
import time

started = time.perf_counter()

# Imports
import json
import jinja2
import socket
import logging

from http import HTTPStatus
from flask import Flask, render_template, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from flask_sqlalchemy import SQLAlchemy

from .helpers.py_helper import crc16
from .private.JinjaUser import JinjaUser
from .config.BaseConfig import BaseConfig, APP_MODE_PRODUCTION
from .helpers.pw_helper import is_anyone_logged
from .helpers.file_helper import file_full_name_parse

# 1/3 This line produce the sidekick-incident, moved to the _register_jinja
# from .helpers.route_helper import private_route, public_route, static_route


# ============================================================================ #
# Private methods
# ---------------------------------------------------------------------------- #
def _register_blueprint_events(app: Flask):
    from .private.routes import bp_private
    from .public.routes import bp_public

    def do_after_blueprint_request(r):
        # @app.teardown_request
        # def shutdown_session(exception=None):
        # It is 'usually'define in teardown_request. but is to often, each time a
        #   "GET /static/img/pages/canoa_fundo.jpeg HTTP/1.1" 304 -
        # it shuts the session.
        # TRYING to debug teardown Firefox webpage
        # try:
        #     if global_sqlalchemy_scoped_session.dirty:
        #         app.logger.error("SqlAlchemySession is dirty.")
        #     cl = (int(r.headers.get("Content-Length", 0)) if r else 0) / 1000
        #     app.logger.debug(f"Ending secession, sending  {cl:,.2f} Kb, with response status [{r.status}].")
        #     # global_sqlalchemy_scoped_session.remove()
        # except Exception as e:
        #     app.logger.error(
        #         f"An error occurred removing the current session [{global_sqlalchemy_scoped_session}]. Error [{e}]."
        #     )

        return r

    bp_private.after_request(do_after_blueprint_request)
    bp_public.after_request(do_after_blueprint_request)

    def static_cache(response):
        # static files: cached 7 days, no revalidation per page (Firefox painted the bg color, then the image: a blink)
        # js/css carry ?v=<APP_VERSION>, a new version is a new URL; send_file downloads (logs, reports) are not `static`
        if request.endpoint == "static":
            response.cache_control.public = True
            response.cache_control.max_age = 7 * 24 * 3600
        return response

    app.after_request(static_cache)

    return


# ---------------------------------------------------------------------------- #
def _register_blueprint_routes(app: Flask):
    from .private.routes import bp_private
    from .public.routes import bp_public

    app.register_blueprint(bp_private)
    app.register_blueprint(bp_public)

    return


# ---------------------------------------------------------------------------- #
def _register_error_handlers(app: Flask):
    """
    App-wide (not blueprint-scoped) handlers for common HTTPStatus errors, so they
    apply to bp_private routes too, not just bp_public (a Flask blueprint's own
    @errorhandler only fires for exceptions raised inside that same blueprint).
    """
    from .config.FormIcons import FormIcons as fi
    from .common.UITextsKeys import UITextsKeys
    from .helpers.ui_db_texts_manager import init_ui_db_texts

    def _error_page(error, code: HTTPStatus):
        ui_db_texts = init_ui_db_texts(UITextsKeys.Section.error)
        _, message = ui_db_texts.set_msg_fatal(f"HTTP-{code.value}")
        # one shared word (DB item "httpErrorTitle", eg. "Erro") reused as the title for every code
        title = f"{ui_db_texts.get_str('httpErrorTitle', 'Error')} &ndash; {code}"
        ui_texts = {
            **ui_db_texts.data(),  # includes msgOnly=True, set by set_msg_fatal above
            UITextsKeys.Page.title: title,
            UITextsKeys.Form.title: title,
            UITextsKeys.Msg.error: message,
            UITextsKeys.Msg.tech: getattr(error, "ui_tech_msg", ""),  # set by common/abort_handler.py
            UITextsKeys.Action.dlg_close: "/",
        }
        return render_template("home/html_error_page.html.j2", code=code, fi=fi.with_icon("http_error"), **ui_texts), code

    @app.errorhandler(HTTPStatus.BAD_REQUEST)
    def bad_request(error):
        return _error_page(error, HTTPStatus.BAD_REQUEST)

    @app.errorhandler(HTTPStatus.UNAUTHORIZED)
    def unauthorized(error):
        return _error_page(error, HTTPStatus.UNAUTHORIZED)

    @app.errorhandler(HTTPStatus.FORBIDDEN)
    def forbidden(error):
        return _error_page(error, HTTPStatus.FORBIDDEN)

    @app.errorhandler(HTTPStatus.NOT_FOUND)
    def not_found(error):
        return _error_page(error, HTTPStatus.NOT_FOUND)

    @app.errorhandler(HTTPStatus.METHOD_NOT_ALLOWED)
    def method_not_allowed(error):
        return _error_page(error, HTTPStatus.METHOD_NOT_ALLOWED)

    @app.errorhandler(HTTPStatus.GONE)
    def gone(error):
        return _error_page(error, HTTPStatus.GONE)

    @app.errorhandler(HTTPStatus.INTERNAL_SERVER_ERROR)
    def internal_error(error):
        return _error_page(error, HTTPStatus.INTERNAL_SERVER_ERROR)

    # Flask-Login's own callback for @login_required routes -- fires *instead of* (never
    # alongside) the UNAUTHORIZED errorhandler above, since defining this callback tells
    # Flask-Login to skip its default abort(401) entirely. Kept here, not in public/routes.py,
    # so every home/html_error_page.html.j2 caller lives in one place.
    @global_login_manager.unauthorized_handler
    def unauthorized_handler():
        return _error_page(None, HTTPStatus.UNAUTHORIZED)

    return


# ---------------------------------------------------------------------------- #
def _register_jinja(
    app: Flask,
    debugUndefined: bool,
    app_name: str,
    app_version: str,
    db_version: str,
    app_brand: str,
    app_brand_alert: bool,
    ui_defaults: str,
):
    from .helpers.types_helper import DB_Texts
    from .helpers.uiact_helper import UiActResponseProxy
    from .helpers.route_helper import private_route, public_route, static_route
    from .helpers.js_consts_helper import JS_FORM_SEC_KEY, JS_FORM_CARGO_ID, js_form_sec_value
    from .config.FormIcons import FormIcons as _fi

    def __get_app_menu(sub_menu_name: str) -> DB_Texts:
        sub_menu: DB_Texts = {}
        if not is_anyone_logged():
            return sub_menu

        from .helpers.ui_db_texts_manager import get_app_menu

        _app_menu = get_app_menu()
        if sub_menu_name in _app_menu:
            sub_menu_str = _app_menu[sub_menu_name]
            sub_menu = json.loads(sub_menu_str)

        return sub_menu

    def __get_main_menu_texts(j_user: JinjaUser | None):
        """The navbar's texts: the strings of appMenu (ui_items, cached as any UI text), as the lookup of
        main_menu.html.j2, mm['sepInsert']; placeholders ({{ app_name }}) rendered; a missing one shows [name]."""
        from .helpers.jinja_helper import process_text
        from .helpers.main_menu_helper import menu_texts
        from .helpers.ui_db_texts_manager import get_app_menu

        strings = get_app_menu() if is_anyone_logged() else {}
        return menu_texts(strings, lambda text: process_text(text, j_user=j_user))

    def __jinja_user_for_template() -> JinjaUser | None:
        if is_anyone_logged():  # 'import jinja_user' only when a user is logged
            from .common.app_context_vars import jinja_user

            return jinja_user
        else:
            return None

    def __is_anyone_logged() -> bool:
        return is_anyone_logged()

    def __get_user_sep_menu_list() -> List[Dict]:
        # Provides de sep menu
        sep_list: List[Dict] = []
        if is_anyone_logged():  # 'import jinja_user' only when a user is logged
            from .common.app_context_vars import app_user

            sep_list = [{"code": user.code, "name": user.fullname} for user in app_user.seps]

        return sep_list

    def __get_dv_version() -> str:
        # A function, not a str global like db_version: ui_db_texts copies the str globals into its cache
        # (frozen at start-up, "?"). This is evaluated at each render, and reading it may refresh it (see DVInfo).
        # Use `{{dv_version()}}`.
        return global_dv_info.version

    def __do_btn_id(action: str, data: str) -> str:
        if not isinstance(data, str):
            raise ValueError("Invalid argument: string expected in __do_btn_id(action: str, data: str)")
        i: int = crc16(data)
        btn_id = f"{action}{format(i, '04x')}"
        return btn_id

    # def __get_email_code() -> str:
    #     value = to_base(generate_random(5), 16)
    #     return value

    # TODO: Merge with ui_db_texts
    app.jinja_env.globals.update(
        app_name=app_name,
        app_version=app_version,
        db_version=db_version,
        dv_version=__get_dv_version,
        app_brand=app_brand,
        app_brand_alert=app_brand_alert,
        ui_defaults=json.loads(ui_defaults),
        static_route=static_route,
        private_route=private_route,
        public_route=public_route,
        do_btn_id=__do_btn_id,
        jinja_user=__jinja_user_for_template,
        is_anyone_logged=__is_anyone_logged,
        app_menu=__get_app_menu,
        main_menu_texts=__get_main_menu_texts,
        sep_menu=__get_user_sep_menu_list,
        ui_act_add=UiActResponseProxy.add,
        ui_act_shw=UiActResponseProxy.show,
        safe_token={"key": JS_FORM_SEC_KEY, "value": js_form_sec_value, "cargo": JS_FORM_CARGO_ID},
        fi=_fi,
    )

    app.jinja_env.filters["fromjson"] = json.loads

    if debugUndefined:
        # Enable DebugUndefined for better error messages in Jinja2 templates
        app.jinja_env.undefined = jinja2.DebugUndefined

    _info("All Jinja functions and global vars of this app have been successfully")
    _info(f"...attached to 'jinja_env.globals' (with debug_templates set to {debugUndefined}).")

    return


# ---------------------------------------------------------------------------- #
def _do_sqlalchemy_scoped_session(uri: str) -> scoped_session:

    # https://docs.sqlalchemy.org/en/20/orm/contextual.html
    # https://flask.palletsprojects.com/en/2.3.x/patterns/sqlalchemy/

    engine = create_engine(uri, future=True)
    new_session = sessionmaker(autocommit=False, autoflush=True, bind=engine)

    return scoped_session(new_session)


# ---------------------------------------------------------------------------- #
def _register_db(app: Flask):

    db = SQLAlchemy()
    db.init_app(app)

    return


# ---------------------------------------------------------------------------- #
def _register_mail(app: Flask, cfg: BaseConfig):

    fm_cfg = cfg.FLASK_MAIL
    app.config["MAIL_SERVER"] = fm_cfg.get("server")
    app.config["MAIL_PORT"] = fm_cfg.get("port")
    app.config["MAIL_USE_TLS"] = fm_cfg.get("use_tls")
    app.config["MAIL_USE_SSL"] = False
    app.config["MAIL_USERNAME"] = cfg.EMAIL_ORIGINATOR
    app.config["MAIL_PASSWORD"] = cfg.EMAIL_API_KEY_PW
    app.config["MAIL_DEBUG"] = cfg.EMAIL_DEBUG
    app.config["MAIL_SUPPRESS_SEND"] = False

    mail = Mail()
    mail.init_app(app)
    _info("The Flask SMTP email server has been successfully initialized.")
    global_sidekick.display.debug(f"The email sender is <{cfg.EMAIL_ORIGINATOR}>")

    return


# ---------------------------------------------------------------------------- #
def _info(text: str):  # shortcut
    global_sidekick.display.info(text)


# ---------------------------------------------------------------------------- #
def _init_ui_db_texts() -> str:
    """
    Check connection with DB Texts provider

    """
    from .common.UITextsKeys import UITextsKeys
    from .helpers.ui_db_texts_manager import db_retrieve_text

    welcome_msg = db_retrieve_text("WelcomeMsg", UITextsKeys.Section.success)
    jinja_ui_defaults = db_retrieve_text("ui_defaults", UITextsKeys.Section.success)

    _info(welcome_msg)

    return jinja_ui_defaults


# ---------------------------------------------------------------------------- #
def _create_app_and_log_file(app_name: str):
    import locale
    from .helpers.db_helper import db_connstr_obfuscate
    from .helpers.log_helper import do_log_file

    # -- the Flask's app
    app = Flask(app_name)
    _info(f"The Flask App, named '{app.name}', was created.")

    # 🖋️ Local alias for clarity — sk rides with sidekick, no duplication.
    # from ..common.app_context_vars import sidekick
    g_sk = cast(Sidekick, global_sidekick)

    # -- config from file
    app.config.from_object(g_sk.config)
    # obfuscate after app is configured
    db_connstr_obfuscate(g_sk.config)
    _info("App's config was successfully bound to the app.")

    # -- config from env vars
    # flask has config.from_prefixed_env()
    app.config.from_prefixed_env(app_name) # type: ignore
    pcName = socket.gethostname().upper()
    _info(f"App's config updated with environment variables from the environment of host [{pcName}].")

    # -- set python locale
    locale_str = g_sk.config.APP_LINUX_LOCALE if OS_IS_LINUX else g_sk.config.APP_WINDOWS_LOCALE
    try:
        locale.setlocale(locale.LC_TIME, locale_str)
        _info(f"{app_name}'s locale set to '{locale_str}' at exactly {g_sk.now().strftime('%c')}")
    except locale.Error as e:
        g_sk.display.error(f"{app_name} locale '{locale_str}' is not available on this system: [{e}].")

    # -- Log file
    if not g_sk.config.LOG_TO_FILE:
        g_sk.config.LOG_FILE_STATUS = "off"
    else:
        cfg = g_sk.config
        # debug mode: the file also takes the DEBUG lines (the start-up's "Messages printed" counts them); production stays at LOG_MIN_LEVEL
        min_level = logging.DEBUG if cfg.APP_DEBUGGING else cfg.LOG_MIN_LEVEL
        error, full_name, level = do_log_file(app, cfg.LOG_FILE_PATH, min_level)
        info = f"file '{full_name}' levels '{level}' and above"
        if not error:
            _info(f"Logging to {info}.")
            g_sk.attach_logger(app.logger)  # the lines displayed so far go to the file, and the next ones too
            g_sk.config.LOG_FILE_STATUS = "ready"
            g_sk.log_filename = file_full_name_parse(full_name)[2]
        else:
            g_sk.config.LOG_FILE_STATUS = "error"
            g_sk.display.error(f"{app_name}'s log {info} creation error: [{error}].")

    return app


# ============================================================================ #
# App + helpers
def create_app():
    from .common.igniter import ignite_app
    from .helpers.email_helper import EmailProvider
    from .common.app_constants import APP_VERSION, APP_NAME, APP_SCHEMA

    # ⚠️ =================================================
    # Global variables should be assigned before any other module
    # imports them. If not, they will remain None even if a value
    # is assigned before being used.

    # === 1/3 Global sidekick  === #
    global global_sidekick

    # see .vscode\launch.json{"configurations": [... , "env": {"FLASK_APP": "FLASK_APP": "main.py",... }
    FLASK_APP_NAME = "main.py"

    # === Check if all mandatory information is ready === #
    global_sidekick, db_version, db_schema, display_mute_after_init = ignite_app(APP_NAME, FLASK_APP_NAME, started)
    _info(f"[{global_sidekick}] instance is now ready to assist you.")
    gcfg = global_sidekick.config  # shortcut

    # == 2/3 Global Scoped SQLAlchemy Session
    global global_sqlalchemy_scoped_session
    db_uri = str(gcfg.SQLALCHEMY_DATABASE_URI)
    global_sqlalchemy_scoped_session = _do_sqlalchemy_scoped_session(db_uri)
    db_uri = None  # is a secret
    _info("A scoped SQLAlchemy session was successfully instantiated.")

    # === Flask App, config it & file log ===`#
    app = _create_app_and_log_file(APP_NAME)

    # === 3/3 Global Jinja Login Manager
    # https://flask-login.readthedocs.io/en/latest/
    global global_login_manager
    global_login_manager = LoginManager()
    global_login_manager.init_app(app)
    _info("The Login Manager has been successfully initialized and attached to the app.")

    # -- create the SMTP provider
    if gcfg.EMAIL_PROVIDER == EmailProvider.SMTP.value:
        _register_mail(app, gcfg)

    # -- Register SQLAlchemy
    _register_db(app)
    _info("The app was registered in SqlAlchemy.")

    # -- Flask-Login's user_loader lives in models/public/user.py (@global_login_manager.user_loader):
    #    import it now, or a page rendered before any login route (eg a 404 on a fresh start) raises
    #    "Missing user_loader" inside Flask-Login's context processor -> 500
    from .models.public import user as _user_model  # noqa: F401

    # -- Register BluePrint events & routes
    _register_blueprint_events(app)
    _info("Added 'after_request' event for all blueprints.")
    _register_blueprint_routes(app)
    _info("The blueprint routes were collected and registered within the app.")

    _register_error_handlers(app)
    _info("App-wide HTTPStatus error handlers were registered.")

    # -- Start  Database User Interface Text Max Module:
    jinja_ui_defaults = _init_ui_db_texts()


    # -- Data Validation Interface

    # -- Jinja2
    db_is_production = db_schema == APP_SCHEMA
    # Brand: the app name on the production schema, otherwise the schema itself (e.g. canoa_dev)
    app_brand = APP_NAME if db_is_production else db_schema
    # Mismatch between the app mode and the schema: production mode on a copy, or any other mode on
    # the production schema (see navigator.html.j2). Debugging is not part of it.
    mode_is_production = gcfg.APP_MODE == APP_MODE_PRODUCTION
    app_mismatch_schema = mode_is_production != db_is_production
    if app_mismatch_schema:
        # tell whoever launched the app (screen / log file), the badge is only seen in a browser
        db_kind = "the production" if db_is_production else "a develop"
        global_sidekick.display.error(f"Canoa is in {gcfg.APP_MODE} mode using {db_kind} DB [{db_schema}].")

    if db_is_production and gcfg.APP_DEBUGGING:
        global_sidekick.display.warn("Debugging is ON on the production DB.")

    # `app_brand_alert` is the name the templates know
    _register_jinja(app, bool(gcfg.DEBUG_TEMPLATES), APP_NAME, APP_VERSION, db_version, app_brand, app_mismatch_schema, jinja_ui_defaults)

    # config sidekick.display
    # debug lines follow the final APP_DEBUGGING (Args only knows CANOA_DEBUG, not the mode's own default)
    global_sidekick.display.debug_output = bool(gcfg.APP_DEBUGGING)
    if display_mute_after_init:
        global_sidekick.display.mute_all = True

    # -- the welcome message from the database UIDBTexts

    return app, global_sidekick


# eof
