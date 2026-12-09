"""
 Equipe da Canoa -- 2024

 Configuration Files for the Application
----------------------------------------
 ⚠️ Attention
---------------------------------------
    This file position is VERY important
    `app_path` must point to the folder
    where main.py is located



 mgd 2024-05-06
 mgd 2024-05-21: Base, Debug, Production
 mgd 2024-10-11: new file for BaseConfig, simplify imports


"""

# cSpell:ignore SQLALCHEMY UNMINIFIED searchpath satelier

import logging
from os import path
from flask import Config

from ..common.app_constants import APP_NAME
from ..helpers.file_helper import path_remove_last_folder
from ..helpers.email_helper import EmailProvider

CONFIG_MANDATORY_KEYS = [
    "SQLALCHEMY_DATABASE_URI",
    "SERVER_ADDRESS",
    "SECRET_KEY",
    "APP_MODE",
]

type TrueInDebug = bool | None
# === Available app/config modes, add yours own mode here (extend)
APP_MODE_PRODUCTION: str = "Production"  # capital P
APP_MODE_DEVELOPMENT: str = "Development"  # capital D
APP_MODE_STAGE: str = "Stage"  # capital S
# ---------------------------
# Get the folder from main.py
_path: str = path_remove_last_folder(path.dirname("" + __file__))
app_path: str = path.abspath(_path)


# Base Class for App Config
# see https://flask.palletsprojects.com/en/latest/config/ for other attributes
class BaseConfig(Config):
    """
    The Base Configuration Class for the App
    ----------------------------------------

    For the `data_validate` process's
    parameters/configuration see: ./config_upload.py
    """

    """ App Identification
        ----------------------------
    """
    # This lines went carranca\common\app_constants.py
    # APP_NAME = APP_NAME
    # APP_VERSION = APP_VERSION
    APP_ROOT = ""  #  f"/{APP_NAME.lower()}"

    """ Canoa Configurations
        --------------------------
    """
    # This is used for generating URLs outside the
    # context of a request
    APPLICATION_ROOT = APP_ROOT
    # Use explicit root path for cookies so browsers send a single cookie
    # Avoid empty APP_ROOT which can lead to duplicate cookies with different
    # paths being set and sent back by the browser.
    SESSION_COOKIE_PATH = "/"
    REMEMBER_COOKIE_PATH = "/"

    # This is the final debug state of the app.
    #  See _get_debug_2 & Fuse
    APP_DEBUGGING: TrueInDebug = None
    # see initialize:
    #  several keys are set to APP_PROPAGATE_DEBUG
    #  when it's config value is None
    APP_PROPAGATE_DEBUG = False
    # set in derived classes
    APP_DEBUG: TrueInDebug = True
    APP_MINIFY_OFF: TrueInDebug = False  #
    APP_MINIFY_MODULES = "css"  # config which modules are enable: "html css js app" # use only spaces
    APP_DISPLAY_DEBUG_MSG: TrueInDebug = None

    APP_MODE = "None"  # see below (enum)

    # UI Texts cache (to avoid multiple DB queries)
    # (see table ui_texts, UIDbTexts.py and carranca.py>global_ui_texts_cache: dict)
    # 0= no cache; -1 < 0 infinite; n > 0 = _n_ minutes
    APP_UI_DB_TEXTS_CACHE_LIFETIME_MIN = 0
    APP_UI_DATETIME_FORMAT = "%H:%M %d/%m/%Y"

    # data_validate's version (see helpers/dv_version_helper.py, carranca.global_dv_info):
    # read it again when older than _n_ minutes; 0 = never refresh
    APP_REFRESH_DV_INFO_MIN = 10

    APP_LINUX_LOCALE = "pt_BR.UTF-8"
    APP_WINDOWS_LOCALE = "Portuguese_Brazil.1252"

    # send to the log all sidekick display text
    SIDEKICK_LOG = True

    """ Helpers Configuration
        --------------------------
    """
    # Registered user on the email API
    EMAIL_ORIGINATOR = ""  # from os_environment
    EMAIL_API_KEY_PW = ""  # from os_environment
    EMAIL_ORIGINATOR_NAME = f"e-mail de {APP_NAME}"
    EMAIL_PROVIDER: str = EmailProvider.SMTP.value
    EMAIL_DEBUG = False
    # Flask Mail info
    FLASK_MAIL = {"server": "smtp.gmail.com", "port": 587, "use_tls": True}

    # "  with key
    # Folders & Paths
    APP_PATH = app_path
    # storage area (user_files, schema_icons...)
    COMMON_PATH = path_remove_last_folder(app_path)

    # The name of the folder for storing sensitive, non-versioned files.
    LOCAL_STORAGE_FOLDER = "local_storage"
    # ⚠️ CRITICAL: This path points to a directory for sensitive, non-versioned files.
    # It MUST NOT be committed to Git or any other version control system. This
    # directory is intended for confidential information such as API keys, service
    # account credentials (e.g., 'canoa-gmail-key.json'), and other secrets that
    # must never be exposed in the codebase.
    # -- there is a backup on Google Drive --
    LOCAL_STORAGE_PATH = path.join(path_remove_last_folder(COMMON_PATH), LOCAL_STORAGE_FOLDER)

    # Specifies the folder name ("spatial_data") used to store all spatial data files uploaded to the application
    SDF_STORAGE_FOLDER = "spatial_data"
    LOCAL_SPATIAL_DATA_PATH = path.join(APP_PATH, SDF_STORAGE_FOLDER)

    # External address of the e-mail links (eg password recovery)
    # HOST: the site's name (eg canoa.satelier.dev.br); when set, the links use it: the certificate and the
    #       front server only know the name. IP: the public IP, asked to EXTERNAL_IP_SERVICE when empty;
    #       the links use it only without a HOST (a server without a name)
    EXTERNAL_IP_SERVICE = "https://checkip.amazonaws.com"
    SERVER_EXTERNAL_SCHEME: str = "https"
    SERVER_EXTERNAL_HOST: str = ""
    SERVER_EXTERNAL_IP: str = ""
    SERVER_EXTERNAL_PORT: str = ""

    """ Flask Configuration
        --------------------------
        https://flask.palletsprojects.com/en/latest/config/
        this must be set individually for each APP_MODE (see config.py)
        to send envvars directly to flask use the FLASK_ prefix
    """
    DEBUG: TrueInDebug = None  # <- True if APP_PROPAGATE_DEBUG else False
    TESTING: TrueInDebug = None  # <- True if APP_PROPAGATE_DEBUG else False
    DEBUG_TEMPLATES: TrueInDebug = None  # <- True if APP_PROPAGATE_DEBUG else False
    DEBUG_RENDERED_TEMPLATES: TrueInDebug = None  # <- True if APP_PROPAGATE_DEBUG else False
    DEBUG_TEMPLATES_HTML_BUGS_FILE_NAME = "last-file-with-bugs-usr_{0}.html"  # {user_id}
    # this does'nt work (spend a day to find out), is SERVER_NAME: SERVER_ADDRESS = ""
    # https://flask.palletsprojects.com/en/latest/config/#SERVER_NAME
    # Inform the application what host and port it is bound to (NO Scheme).
    # SERVER_NAME = '' use it after understand how
    PREFERRED_URL_SCHEME = ""
    SECRET_KEY = ""
    SESSION_COOKIE_NAME = f"{APP_NAME.lower()}"

    """ SQLAlchemy
        --------------------------
    """
    SQLALCHEMY_DATABASE_URI = ""  # from os_environment
    # only the password, after the user: postgresql://canoa:*******@host (`\1` = "//user")
    SQLALCHEMY_DATABASE_URI_REMOVE_PW_REGEX = r"(//[^:/@]*):[^@]*@"
    SQLALCHEMY_DATABASE_URI_REPLACE_PW_STR = r"\1:*******@"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    """ Log to file configuration
        --------------------------
    """
    LOG_TO_FILE = True  # Log
    LOG_MIN_LEVEL = logging.INFO
    # folder is log_files & HTML_TEMPLATE_BUGS file, anchored to the app folder (not the launch directory)
    LOG_FILE_FOLDER = "log_files"
    LOG_FILE_PATH = path.join(APP_PATH, LOG_FILE_FOLDER)
    LOG_FILE_STATUS: str = "?"  # internal set at startup

    """ Database constant
        --------------------------
    """
    # see canoa.vw_scm_sep
    SCM_SEP_SEPARATOR = "/"


# eof
