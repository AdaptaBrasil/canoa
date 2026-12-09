"""
Second step:
    - Make the working file, by its origin:
        - L (upload):      written from the request
        - C (cloud link):  already downloaded into the working folder
        - S (revalidation): the stored file, linked (or copied) under the new ticket name,
                            so `unzip`, `submit` and the received files download find it like any other.
    - Register the file in the user_data_files table with a unique name and process information.
    - The record will be updated upon completion of the process and at other steps.

    A revalidation receives & checks no file: `a_received_at` & `c_check_started_at` stay NULL (cargo's None).

Part of Canoa `File Validation` Processes

Equipe da Canoa -- 2024 —— 12.2026
mgd
"""

# cSpell:ignore ccitt

from os import link, path, remove
from zlib import crc32
from shutil import copy2
from typing import Tuple

from .Cargo import Next_Cargo, Cargo
from ...helpers.py_helper import OS_IS_WINDOWS, now
from ...helpers.file_helper import file_crc32
from ...common.app_context_vars import sidekick
from ...common.app_error_assistant import ModuleErrorCode
from ...models.private.user_data_files import UserDataFiles


def _save_uploaded_file(full_name: str, file_obj: object) -> Tuple[int, int]:
    """saves on local disk the uploaded file"""
    # create the uploaded_file, from file_obj
    with open(full_name, "wb") as file:
        content = file_obj.read()
        file_crc = crc32(content)
        file_size = file.write(content)
    return file_size, file_crc


def _link_or_copy(src_full_name: str, work_fname: str) -> str:
    """hard link costs no disk space; copy when the file system can't link"""
    try:
        link(src_full_name, work_fname)
        return "linked"
    except FileExistsError:
        raise
    except OSError:
        copy2(src_full_name, work_fname)
        return "copied"


def register(cargo: Cargo, file_data: object | str | None) -> Next_Cargo:
    """`file_data`: the uploaded file object (L); unused for C & S (`cargo.pd.stored_file`)"""
    proc = "[register]: "
    error_code = 0
    task_code = 1
    msg_exception = ""
    file_saved = cargo.pd.file_was_downloaded
    file_registered = False
    work_fname = cargo.pd.working_file_full_name()
    try:
        task_code += 1  # 2
        register_started_at = now()
        file_size = 0
        file_crc = 0
        if cargo.pd.file_was_downloaded:
            # C: already in the working folder
            task_code += 2  # 4
            file_size, file_crc = path.getsize(work_fname), file_crc32(work_fname)
        elif cargo.pd.file_was_received:
            # L: written from the request
            task_code += 1  # 3
            file_size, file_crc = _save_uploaded_file(work_fname, file_data)
            file_saved = True
        else:
            # S: the stored file, its size & crc32 from its record (checked in check_stored)
            task_code += 3  # 5
            src_full_name, file_size, file_crc = cargo.pd.stored_file
            if path.normcase(path.abspath(src_full_name)) == path.normcase(path.abspath(work_fname)):
                # never happens (new ticket), but `remove(work_fname)` below must never delete the source
                raise ValueError(f"The working file is the stored file [{src_full_name}].")
            how = _link_or_copy(src_full_name, work_fname)
            file_saved = True
            sidekick.display.info(f"{proc}The stored file was {how} as [{work_fname}].")

        task_code = 6  # 6
        # cargo.table_udf_key == (set after insert)
        user_dataFiles_key = cargo.pd.file_ticket
        UserDataFiles.insert(
            user_dataFiles_key,
            id_users=cargo.user.id,
            id_sep=cargo.sep_data.id,  # this is an FK
            id_spd=cargo.sep_data.spd_id,  # this is an FK, the SEP's current spatial data
            user_receipt=cargo.pd.user_receipt,
            app_version=cargo.app_version,
            process_version=cargo.process_version,
            # file info
            file_crc32=file_crc,
            file_name=cargo.pd.received_file_name,
            file_origin=cargo.pd.file_origin,
            file_size=file_size,
            from_os="W" if OS_IS_WINDOWS else "L",  # Linux
            original_name=cargo.pd.received_original_name,
            # process times
            a_received_at=cargo.received_at,
            b_process_started_at=cargo.process_started_at,
            c_check_started_at=cargo.check_started_at,
            d_register_started_at=register_started_at,
            log_file_name=sidekick.log_filename,
        )
        task_code += 1  # 7
        # After registered, table_udf_key has a value, set in cargo.file_registered
        # so process.end knows what to do (update or skip)
        file_registered = cargo.file_registered(user_dataFiles_key)
        sidekick.display.info(f"{proc}The file information record was inserted into the table.")
    except Exception as e:
        error_code = ModuleErrorCode.RECEIVE_FILE_REGISTER.value + task_code
        msg_exception = str(e)
        msg_fatal = f"Error registering the file [{cargo.pd.received_file_name}]"
        msg_deleted = ""
        if file_saved and not file_registered:
            remove(work_fname)
            msg_deleted = " (so it was locally deleted)"
        sidekick.display.fatal(f"{proc}{msg_fatal}{msg_deleted}. Error: [{msg_exception}].")

    # goto module unzip
    return cargo.update(error_code, "", msg_exception, {}, {})


# eof
