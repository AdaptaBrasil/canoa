"""
Process (File, Path structure, user) Data

see README.md
Part of Canoa `File Validation` Processes

Equipe da Canoa -- 2024
mgd
"""

# cSpell:ignore pylance

from os import path
from typing import Tuple

from ...helpers.py_helper import is_str_none_or_empty
from ...helpers.user_helper import get_file_ticket, get_user_receipt
from ...helpers.file_helper import path_remove_last_folder
from ..received_files.constants import FILE_ORIGIN_CLOUD, FILE_ORIGIN_STORAGE


class ProcessData:
    """
    Received (upload | download) File Path Configurations, Folders and
    file name see README.md
    """

    FAKE_REPORT_NAME = "fake_report.pdf"  # repo root, next to run_fake_validate.*

    class _User:
        def __init__(self, downloaded: str, uploaded: str, folder: str):
            self.downloaded = path.join(downloaded, folder)
            self.uploaded = path.join(uploaded, folder)
            self.folder = folder

    class _Folder:
        # names are from the point of view of ''data_validate''
        validate_output = "report"  # 'data_validate' writes is output here
        validate_input = "data"  # reads input (unzip files) from here
        validate_lock = "_lock"  # per user TTL Lock folder & file 2025.06
        # this is a shared folder
        data_tunnel = "data_tunnel"
        # this is a local folder to keep all uploaded files
        uploaded_files = "uploaded"
        # this is a local folder to keep all downloaded files
        downloaded_files = "downloaded"
        # this is a local for uploaded, downloaded & others users files
        user_files = "user_files"

    class _Lock:
        # processing lock for a user folder.
        file_name = "_validating.lock"
        """
        SELECT
            AVG(EXTRACT(EPOCH FROM (z_process_end_at - a_received_at)) / 60) AS avg_minutes
        FROM canoa.user_data_files
        WHERE report_ready_at IS NOT null and error_code = 0
        """
        # today 2026.06.23 is 1.54  min
        # Time To Live in minutes
        ttl_min = 8

    class _Path:
        # to assist pylance
        data_tunnel_user_write = ""
        data_tunnel_user_read = ""
        data_tunnel_user_lock = ""

        def __init__(
            self,
            si,
            user_folder: str,
            common_folder: str,
            data_validate_folder: str,
            batch_name: str,
        ):

            def _common_user_folder(folder: str):
                return path.join(
                    ("." if common_folder is None else common_folder),
                    ProcessData._Folder.user_files,
                    folder,
                )

            # Path to all user's files are kept
            self.user = ProcessData._User(
                _common_user_folder(ProcessData._Folder.downloaded_files),
                _common_user_folder(ProcessData._Folder.uploaded_files),
                user_folder,
            )

            self.working_folder = self.user.downloaded if si.file_was_downloaded else self.user.uploaded
            # Path to the patent folder off both apps: canoa and data_validate
            self.apps_parent_path = path_remove_last_folder(common_folder)

            # Path to a common folder to be used by both apps canoa & data_validate
            data_tunnel = path.join(self.apps_parent_path, ProcessData._Folder.data_tunnel)
            # Path where the user's zip file is extracted
            self.data_tunnel_user_write = path.join(data_tunnel, user_folder, ProcessData._Folder.validate_input)
            # Path where the data_validate write the report
            self.data_tunnel_user_read = path.join(data_tunnel, user_folder, ProcessData._Folder.validate_output)
            # Path where a Lock with TTL file is created
            self.data_tunnel_user_lock = path.join(data_tunnel, user_folder, ProcessData._Folder.validate_lock)
            # An external batch file source (copy from here to 'data_tunnel' if not exists there or this is newer)
            self.batch_source_name = path.join(common_folder, batch_name)

            # An external batch file, that calls `data_validate` with arguments (see submit.py)
            self.batch_full_name = path.join(data_tunnel, batch_name)

            # The fake validator's report (run_fake_validate.* copies it as the report): travels with the batch file
            self.fake_report_source_name = path.join(common_folder, ProcessData.FAKE_REPORT_NAME)
            self.fake_report_full_name = path.join(data_tunnel, ProcessData.FAKE_REPORT_NAME)

            # External batch origin (copy from here if not exists or newer)
            self.data_validate = path.join(self.apps_parent_path, data_validate_folder)

    def __init__(
        self, user_code: str, user_folder: str, common_folder: str, data_validate_folder: str, batch_name: str, file_origin: str
    ):
        self._user_folder = user_folder
        # This is a unique key for the file name and a unique key in the data base
        self.file_ticket = get_file_ticket(user_code)  # = user_code
        # This is an (expected) unique code used as a 'receipt' number for the user (eg see email)
        self.user_receipt = get_user_receipt(self.file_ticket)
        self.folder = self._Folder()  # not really needed, but conventions.
        self.file_origin = file_origin  # FILE_ORIGIN_* (L, C or S), saved in user_data_files.file_origin
        self.file_was_downloaded = file_origin == FILE_ORIGIN_CLOUD
        self.file_was_uploaded = not self.file_was_downloaded  # L & S: the uploaded folder
        self.file_was_received = file_origin != FILE_ORIGIN_STORAGE  # L & C: the user sent it; S: revalidation
        self.path = self._Path(self, user_folder, common_folder, data_validate_folder, batch_name)
        # values are given in receive_file.py (& revalidate_file.py)
        self.received_file_name = ""
        self.received_original_name = ""
        # revalidation (S): the stored file's (full_name, size, crc32), set in revalidate_file.py
        self.stored_file: Tuple[str, int, int] | None = None
        # lock
        self.lock = self._Lock()

    def working_file_name(self) -> str:
        return "" if is_str_none_or_empty(self.received_file_name) else f"{self.file_ticket}_{self.received_file_name}"

    def working_file_full_name(self):
        return path.join(self.path.working_folder, self.working_file_name())


# eof
