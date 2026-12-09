"""
Revalidation, first step:
    - Verify that the stored file still exists, with the same size & crc32 of its source record.
    - Verify the existence of processing folders and ensure the rest of the infrastructure is ready.

    No file is received: `c_check_started_at` is kept NULL.

Part of Canoa `File Validation` Processes (Revalidation)

Equipe da Canoa -- 09.2026
mgd
"""

# cSpell:ignore crc
from os import path

from .Cargo import Next_Cargo, Cargo
from ...helpers.py_helper import is_str_none_or_empty
from ...helpers.file_helper import file_must_exist, ensure_folder_exists, file_crc32
from ...common.app_context_vars import sidekick
from ...common.app_error_assistant import ModuleErrorCode


def rv_check(cargo: Cargo, src_full_name: str, src_file_size: int, src_file_crc32: int) -> Next_Cargo:
    msg_exception = ""
    task_code = -1
    cs = cargo.pd
    proc = "[rv_check]: "

    try:
        # task codes 14..18: `check.py` uses 1..13 & 19 of RECEIVE_FILE_CHECK
        if is_str_none_or_empty(cargo.user.email):
            task_code = 2
        elif is_str_none_or_empty(cargo.validate_process_cfg.output_file.name):
            task_code = 4
        elif is_str_none_or_empty(cargo.validate_process_cfg.output_file.ext):
            task_code = 5
        elif is_str_none_or_empty(cargo.validate_process_cfg.spd_data_file.name) and (cargo.sep_data.spd_id > 0):
            task_code = 6
        elif not ensure_folder_exists(cs.path.working_folder):
            task_code = 9
        elif not ensure_folder_exists(cs.path.data_tunnel_user_read):
            task_code = 10
        elif not ensure_folder_exists(cs.path.data_tunnel_user_write):
            task_code = 11
        elif not path.isfile(cs.path.batch_source_name):
            task_code = 12
        elif not file_must_exist(cs.path.batch_full_name, cs.path.batch_source_name, True):
            task_code = 13
        elif cargo.validate_process_cfg.use_fake_validator and not file_must_exist(
            cs.path.fake_report_full_name, cs.path.fake_report_source_name, True
        ):
            task_code = 17  # to complete the fake process, its report must be found in data_tunnel
        elif not path.isfile(src_full_name):
            task_code = 14
        elif cargo.validate_process_cfg.validate_process_debugging:
            task_code = 0
            sidekick.display.warn(f"{proc}Size & CRC32 checks skipped (VALIDATE_PROCESS_DEBUGGING).")
        elif (file_size := path.getsize(src_full_name)) != src_file_size:
            task_code = 15
            sidekick.display.error(f"{proc}Size mismatch: stored {file_size:,}b, registered {src_file_size:,}b.")
        elif (file_crc := file_crc32(src_full_name)) != src_file_crc32:
            task_code = 16
            sidekick.display.error(f"{proc}CRC32 mismatch: stored {file_crc}, registered {src_file_crc32}.")
        else:
            task_code = 0

        if task_code > 0:
            sidekick.display.error(f"{proc}The stored file [{src_full_name}] failed in module `rv_check` with code {task_code}.")
        else:
            sidekick.display.info(f"{proc}The stored file [{src_full_name}] was successfully checked.")

    except Exception as e:
        msg_exception = str(e)
        task_code = 18
        sidekick.display.fatal(f"{proc}Exception [{e}], code {task_code}, while verifying the stored file [{src_full_name}].")

    # goto module register.py (the stored file is in cargo.pd.stored_file)
    error_code = 0 if task_code == 0 else ModuleErrorCode.RECEIVE_FILE_CHECK.value + task_code
    return cargo.update(error_code, "", msg_exception, {"file_data": None})


# eof
