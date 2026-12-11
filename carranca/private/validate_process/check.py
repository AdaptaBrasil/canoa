"""
First step, shared by the upload and the revalidation:
    - check: the received file (upload, cloud link): name, length, extension.
    - check_stored: the stored file (revalidation): it still exists, with the same size & crc32 of its source record.
      No file is received: `c_check_started_at` is kept NULL.
    - Both: verify the existence of processing folders and ensure the rest of the infrastructure is ready.

Task codes (of RECEIVE_FILE_CHECK): 1, 3, 7, 8 the received file; 2, 4..6, 9..13, 17 the infrastructure;
14..16 the stored file; 18 (check_stored) & 19 (check) an exception.

Part of Canoa `File Validation` Processes

Equipe da Canoa -- 2024 —— 06.2026 —— 12.2026 (rv_check merged)
mgd
"""

# cSpell:ignore werkzeug ext crc
from os import path
from typing import List

from .Cargo import Next_Cargo, Cargo
from ...helpers.db_helper import get_str_field_length
from ...helpers.py_helper import is_str_none_or_empty, now
from ...helpers.file_helper import file_must_exist, ensure_folder_exists, is_same_file_name, file_crc32
from ...common.app_context_vars import sidekick
from ...common.app_error_assistant import ModuleErrorCode
from ...models.private.user_data_files import UserDataFiles


def _infrastructure_task_code(cargo: Cargo) -> int:
    """Tests shared by the upload and the revalidation: e-mail, config, folders, batch; 0 = ok"""
    cs = cargo.pd
    cfg = cargo.validate_process_cfg

    if is_str_none_or_empty(cargo.user.email):
        return 2
    elif is_str_none_or_empty(cfg.output_file.name):
        return 4
    elif is_str_none_or_empty(cfg.output_file.ext):
        return 5
    elif is_str_none_or_empty(cfg.spd_data_file.name) and (cargo.sep_data.spd_id > 0):
        return 6
    elif not ensure_folder_exists(cs.path.working_folder):
        return 9
    elif not ensure_folder_exists(cs.path.data_tunnel_user_read):
        return 10
    elif not ensure_folder_exists(cs.path.data_tunnel_user_write):
        return 11
    elif not path.isfile(cs.path.batch_source_name):
        return 12
    elif not file_must_exist(cs.path.batch_full_name, cs.path.batch_source_name, True):
        return 13
    elif cfg.use_fake_validator and not file_must_exist(cs.path.fake_report_full_name, cs.path.fake_report_source_name, True):
        return 17  # to complete the fake process, its report must be found in data_tunnel
    else:
        return 0


def check(cargo: Cargo, file_data: object | str, valid_ext: List[str]) -> Next_Cargo:
    """Upload: the received file (1, 3, 7, 8), then the infrastructure"""
    error_code = 0
    msg_error = ""
    msg_exception = ""
    task_code = -1
    cs = cargo.pd
    cargo.check_started_at = now()
    receive_method = "downloaded" if cs.file_was_downloaded else "uploaded"
    proc = "[check]: "

    try:
        file_name_max_len = get_str_field_length(UserDataFiles, "file_name")

        if file_data is None:
            task_code = 1
        elif is_str_none_or_empty(cs.received_file_name):
            task_code = 3
        elif len(cs.received_file_name) > file_name_max_len:
            task_code = 7
        elif not any(cs.received_file_name.lower().endswith(ext.strip().lower()) for ext in valid_ext):
            task_code = 8
            msg_error = "receiveFileCheck_bad_ext"  # not a ZIP; in practice a cloud file (validate_file's 211 stops a local one)
        else:
            task_code = _infrastructure_task_code(cargo)

        # check done
        if task_code > 0:
            sidekick.display.error(
                f"{proc}The {receive_method} file [{cs.received_file_name}] failed in module `check` with code {task_code}."
            )
        else:
            if not is_same_file_name(cs.received_original_name, cs.received_file_name):
                sidekick.display.info(
                    f"{proc}The {receive_method} file [{cs.received_original_name}] has been renamed to [{cs.received_file_name}]."
                )
            sidekick.display.info(f"{proc}The {receive_method} file [{cs.received_file_name}] was successfully verified.")

    except Exception as e:
        msg_exception = str(e)
        # is the highest possible (see ModuleErrorCode.RECEIVE_FILE_CHECK.value + 1)
        task_code = 19
        sidekick.display.fatal(
            f"{proc}Exception [{e}], code {task_code}, occurred in module `check` while validating the {receive_method} file [{cs.received_original_name}]."
        )

    # goto module register.py
    error_code = 0 if task_code == 0 else ModuleErrorCode.RECEIVE_FILE_CHECK.value + task_code
    return cargo.update(error_code, msg_error, msg_exception, {"file_data": file_data})


def check_stored(cargo: Cargo, src_full_name: str, src_file_size: int, src_file_crc32: int) -> Next_Cargo:
    """Revalidation: the infrastructure, then the stored file (14, 15, 16)"""
    msg_exception = ""
    task_code = -1
    proc = "[check]: "

    try:
        if (task_code := _infrastructure_task_code(cargo)) > 0:
            pass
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
            sidekick.display.error(f"{proc}The stored file [{src_full_name}] failed in module `check_stored` with code {task_code}.")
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
