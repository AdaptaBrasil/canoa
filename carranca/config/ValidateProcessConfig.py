"""
ValidateProcessConfig.py

Configuration for the validation process

(./private/validate_process)
Stores the configurable parameters required at each step

see README.md
Part of Canoa `File Validation` Processes

Equipe da Canoa -- 2024
mgd

"""

# cSpell:ignore

from enum import IntEnum
from typing import NamedTuple
from ..helpers.py_helper import OS_IS_WINDOWS, get_envvar


class OutputFile(NamedTuple):
    name: str
    ext: str


class DataValidateApp(NamedTuple):
    batch: str  # batch file name
    folder: str  # folder name
    ui_name: str  # the name of the app to display to user/log/etc
    flags: str  # flags for the app
    flag_debug: str  # debug flag
    # named arguments
    na_user_name: str  # user name argument
    na_file_name: str  # file name argument
    na_schema_se: str  # schema sector argument
    na_in_folder: str  # input folder argument
    na_out_folder: str  # output folder argument


class ValidateProcessConfig:
    _debug_process = None  # None -> set by param debug (see flag_debug)
    # ⚠️ True ONLY while testing/merging process.py & rv_process.py: modules may skip checks (eg check_stored size & crc32)
    VALIDATE_PROCESS_DEBUGGING = False
    # ⚠️ True to run run_fake_validate.* (dev without data_validate); ignored outside debug, so never in production
    USE_FAKE_VALIDATOR = False
    # ⚠️ True to keep the report on this PC (a copy in the log folder, LOG_FILE_PATH) and send no email (eg no SMTP);
    # ignored outside debug, so never in production
    KEEP_REPORT_NO_EMAIL = False

    class SpdDataExport(IntEnum):
        NONE = 0
        ID = 1
        FIELDS = 2  # spatial_data_files.field_ID, .field_name, .field_alt_name
        ATTRIBUTES = 3  # All atributes in file_data:fields.has_values
        FULL = 4

    def __init__(self, debug=False):  #: BaseConfig
        # dv_app `data_validate` app output file name and extension
        self.output_file = OutputFile(name="data_report", ext=".pdf")
        self.spd_data_file = OutputFile(name="spd_data", ext=".json")
        # send noto data_validate full
        # export Spatial data to data_validate full content of spatial_data_files.file_data:json | only values:[{field: value}]
        self.spd_data_export = self.SpdDataExport.ATTRIBUTES
        self.use_fake_validator = debug and ValidateProcessConfig.USE_FAKE_VALIDATOR  # never in production
        batch_name = "run_fake_validate." if self.use_fake_validator else "run_validate."
        self.dv_app = DataValidateApp(
            batch=batch_name + ("bat" if OS_IS_WINDOWS else "sh"),  # TODO: OS_IS_LINUX
            folder="data_validate",  # ./<common_folder>/<folder>/python main.py
            ui_name="data_validate",  # user interface name
            flags="--no-spellchecker" if OS_IS_WINDOWS else "",  # any needed flags
            flag_debug="--debug",  # if self.debug_process is True, then use this flag
            # named argument
            na_schema_se="--sector",
            na_user_name="--user",
            na_file_name="--file",
            na_in_folder="--input_folder",
            na_out_folder="--output_folder",
        )
        # remove data_validate temporary files from (...data_tunnel/<user_code>/
        # ⚠️ set to False ONLY for debugging process
        self.remove_user_folders = True
        _debug = ValidateProcessConfig._debug_process  # hard coded debug flag
        self.debug_process = debug if _debug is None else bool(_debug)
        self.validate_process_debugging = debug and ValidateProcessConfig.VALIDATE_PROCESS_DEBUGGING  # never in production
        self.keep_report_no_email = debug and ValidateProcessConfig.KEEP_REPORT_NO_EMAIL  # never in production
        self.stdout_result_pattern = r"<\{\"data_validate\":.*?}>"
        # reports's email cc recipients ("" without CANOA_EMAIL_REPORT_CC: the attribute was missing, email.py failed, code 276)
        self.report_email_cc: str = get_envvar("EMAIL_REPORT_CC") or ""


# eof
