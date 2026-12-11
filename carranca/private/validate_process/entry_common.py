"""
Code shared by the validation entry points
(validate_file.py: upload, revalidate_file.py: revalidation):
    new_process_data: the validate process config & a ProcessData for the current user
    admit:            the user's work area: lock folder, lock, the [init] cleanup of the work folders
    cleanup_folders:  removes the user's work folders (data, report) and the lock folder ([init] & [exit])
    lock_process:     checks/acquires the processing lock of the user's folder (one validation per user at a time)

    The lock is a sentinel file in the user's lock folder, with a lazy TTL (`pd.lock.ttl_min`):
    an older lock file is a stale one, left by a crashed process, and is replaced.

    Each entry point turns admit's status into its own message (validate_file: the form,
    revalidate_file: a key for sep_validate), and releases the lock in its `finally` (cleanup_folders "exit").

Part of Canoa `File Validation` Processes

Equipe da Canoa -- 2024 —— 12.2026
mgd
"""

import time
import shutil
from os import path, remove
from math import ceil
from typing import Tuple

from .ProcessData import ProcessData
from ...helpers.file_helper import ensure_folder_exists
from ...config.ValidateProcessConfig import ValidateProcessConfig

# the ui_db_texts section of both entry points, and of the keys the shared modules return
VALIDATE_PROCESS_SECTION = "validateProcess"

# the error key when a module gives none (Cargo.default_error)
RECEIVE_FILE_DEFAULT_ERROR: str = "uploadFileError"

# lock_process: 0 acquired, > 0 the remaining minutes (locked by another request), or LOCK_ERROR
LOCK_ACQUIRED = 0
LOCK_ERROR = -1

# admit: ADMITTED (the lock is held), > 0 the remaining minutes, or one of the errors below
ADMITTED = LOCK_ACQUIRED
ADMIT_LOCK_ERROR = LOCK_ERROR
ADMIT_FOLDER_ERROR = -2  # the lock folder could not be created
ADMIT_CLEANUP_ERROR = -3  # the work folders could not be cleaned (the lock is released)


def new_process_data(file_origin: str) -> Tuple[ValidateProcessConfig, ProcessData]:
    """The validate process config and a ProcessData for the current user (`app_user`)"""
    from ...common.app_context_vars import sidekick, app_user

    cfg = ValidateProcessConfig(sidekick.debugging)
    pd = ProcessData(
        app_user.code,
        app_user.folder,
        sidekick.config.COMMON_PATH,
        cfg.dv_app.folder,
        cfg.dv_app.batch,
        file_origin,
    )
    return cfg, pd


def admit(pd: ProcessData) -> int:
    """
    Prepares the user's work area: the lock folder, the lock, and the [init] cleanup of the work folders.
    Returns ADMITTED (the caller holds the lock, and releases it), the remaining minutes (> 0),
    or ADMIT_LOCK_ERROR, ADMIT_FOLDER_ERROR, ADMIT_CLEANUP_ERROR (no lock held).
    """
    if not ensure_folder_exists(pd.path.data_tunnel_user_lock):
        return ADMIT_FOLDER_ERROR
    elif (lock_result := lock_process(pd)) != LOCK_ACQUIRED:
        return lock_result  # the remaining minutes or LOCK_ERROR
    elif not cleanup_folders("init", pd, True, False):
        cleanup_folders("init", pd, False, True)  # release the lock: the caller does not hold it
        return ADMIT_CLEANUP_ERROR

    return ADMITTED


def lock_process(pd: ProcessData) -> int:
    """
    Checks/acquires the processing lock of the user's folder.
    Returns LOCK_ACQUIRED (0), the remaining minutes (> 0) if locked, or LOCK_ERROR (-1).
    """
    from ...common.app_context_vars import sidekick

    lock_file = path.join(pd.path.data_tunnel_user_lock, pd.lock.file_name)
    if path.isfile(lock_file):
        age_minutes = (time.time() - path.getmtime(lock_file)) / 60
        if (remaining := pd.lock.ttl_min - age_minutes) > 0:
            return ceil(remaining)

        # maybe a 'stale lock left by a crashed process' — remove before recreating
        # TODO 2026-07-23 ver se existe processo travado e fecha-o (psutil), Refs #94
        try:
            remove(lock_file)
        except OSError:
            pass  # another concurrent request may have just removed it — that's fine

    # create it
    try:
        open(lock_file, "x").close()
        return LOCK_ACQUIRED
    except FileExistsError:
        # lost the race against another request, treat as locked
        return pd.lock.ttl_min
    except Exception as e:
        sidekick.display.error(f"[lock]: Lock process on folder [{lock_file}] failed: {e}.")
        return LOCK_ERROR


def cleanup_folders(proc: str, pd: ProcessData | None, rm_user_folders: bool, rm_lock_folder: bool) -> bool:
    """
    Removes the user's work folders (`rm_user_folders`) and the lock folder (`rm_lock_folder`).
    `proc` is the log tag: `init` (before a validation) or `exit` (after it).
    Returns True when every folder asked for is gone.
    """
    from ...common.app_context_vars import sidekick

    if not pd:
        return False

    def _rm(folder: str):
        kind = sidekick.display.Kind
        _k = kind.FATAL
        try:
            if not path.isdir(folder):
                # the normal case: the previous run's [exit] already removed it
                result, _k = ("not found.", kind.DEBUG)
            elif shutil.rmtree(folder) or path.isdir(folder):  # rmtree(folder) -> None
                result, _k = ("not removed", kind.FATAL)
            else:
                result, _k = ("removed.", kind.INFO)

            sidekick.display.print(_k, f"[{proc}]: The intermediate process folder '{folder}' was {result}")
        except Exception as e:
            sidekick.display.error(
                f"[{proc}]: The contents of the intermediate process folders {folder} was *not* removed due to an error: [{e}]."
            )

        return _k in [kind.INFO, kind.DEBUG]  # removed, or already gone

    _w = True
    _r = True
    _l = True
    if rm_lock_folder:
        _l = _rm(pd.path.data_tunnel_user_lock)

    if rm_user_folders:
        _w = _rm(pd.path.data_tunnel_user_write)
        _r = _rm(pd.path.data_tunnel_user_read)

    return _w and _r and _l  # don't concatenate functions ;—)


# eof
