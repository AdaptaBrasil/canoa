"""
File helpers

Equipe da Canoa -- 2024
mgd
"""

import os
import shutil
from os import path, makedirs
from zlib import crc32
from typing import Optional, Tuple

from .py_helper import ms_since_midnight, now


def file_full_name_parse(file_full_name: str) -> Tuple[str, str, str]:
    """split full path into 3 components:
    drive, path, filename"""
    drive, path = os.path.splitdrive(file_full_name)
    _, filename = os.path.split(path)
    return (drive, path, filename)


def path_get_last_folder(folder_path: str) -> str:
    folders = folder_path.split(path.sep)
    if len(folders) < 1:
        return ""
    else:
        last_folder = folders[-1]
        return last_folder


def path_remove_last_folder(folder_path: str) -> str:
    # remove the last folder form the path (~ cd..)
    folders = folder_path.split(path.sep)
    if len(folders) < 2:
        return ""
    else:
        short_path = path.sep.join(folders[:-1])
        return short_path


def change_file_ext(file: str, ext: str = ""):
    """
    Changes the extension of a given file.

    Args:
        file: The original file name.
        ext: The new extension to be applied.
             Should include the dot (e.g., '.txt').
             If not provided, the extension is removed.

    Returns:
        The file name with the new extension.
    """
    root, _ = path.splitext(file)
    new_file = root + ext
    return new_file


def is_first_param_newer(newer_full_name: str, older_full_name: str) -> Optional[bool]:
    newer_stat = os.stat(newer_full_name) if path.isfile(newer_full_name) else None
    older_stat = os.stat(older_full_name) if path.isfile(older_full_name) else None

    if newer_stat is None or older_stat is None:
        return None
    else:
        return newer_stat.st_mtime > older_stat.st_mtime


def file_must_exist(file_full_name: str, source_full_name: str, replace_if_newer: bool = False) -> bool:
    """
    Checks if a file exists and optionally replaces it if newer.

    Args:
        file_full_name: File to check
        source_file: The source file to copy or replace if newer
        replace_if_newer: If True, replaces the file if the source is newer

    Returns:
        True if the file was successfully replaced or copied, False otherwise.
    """
    source_exists = path.isfile(source_full_name)
    done = path.isfile(file_full_name)
    try:
        if done and not replace_if_newer:
            return True
        elif not source_exists:
            return False
        elif is_first_param_newer(source_full_name, file_full_name) or not done:
            if done:
                os.remove(file_full_name)
            shutil.copy2(source_full_name, file_full_name)  # content and mode: a launcher .sh keeps its +x

    except OSError as e:
        from ..common.app_context_vars import sidekick

        sidekick.display.error(f"Error {('replacing' if done else 'copying file')} [{source_full_name}] to [{file_full_name}]: {e}")
    finally:
        done = path.isfile(file_full_name)
    return done


def ensure_folder_exists(full_path: str) -> bool:
    done = path.isdir(full_path)
    try:
        if not done:
            makedirs(full_path)
            done = True
    except Exception as e:
        from ..common.app_context_vars import sidekick

        done = False
        sidekick.display.error(f"Error creating folder {full_path}, {e}")

    return done


def is_same_file_name(file1: str, file2: str):
    return path.normcase(file1) == path.normcase(file2)


def get_unique_filename(base_name: str, ext: str = "") -> str:
    """Creates a Unique file name based on the amount of mili seconds since midnight"""
    # https://strftime.org/
    today_str = now().strftime("%Y-%m-%d")  # 4-2-2_6
    ms = ms_since_midnight(True)
    filename = f"{base_name}{today_str}_{ms}{ext}"
    return filename


def file_crc32(full_name: str, chunk_size: int = 1024 * 1024) -> int:
    """CRC32 of a file, read in chunks (1 MiB): a large zip never sits whole in memory"""
    file_crc = 0
    with open(full_name, "rb") as file:
        while chunk := file.read(chunk_size):
            file_crc = crc32(chunk, file_crc)
    return file_crc


# eof
