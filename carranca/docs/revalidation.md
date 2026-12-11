# Revalidation — one SEP's stored file

Runs a file **already stored** through `data_validate` again (validator or SEP spatial data updated).
Refs #61, second layer of "Validar Visíveis" (`sep_validate.py`). 2026-09-16; merged with the upload 2026-12-10 (β 6.28).

## Modules

The upload (`validate_file.py`) and the revalidation share every module of `validate_process/`:

| Module | Role |
|---|---|
| `private/revalidate_file.py` | Entry point `revalidate_file(udf_id)` → `(error_code, msg_kind, msg_text)`. Loads record, SEP & manager, builds `ProcessData`, admits (lock), cleans up. No request/template: `sep_validate.py` (POST) calls it and displays the message. |
| `validate_process/entry_common.py` | Shared by both entry points: `new_process_data`, `admit` (lock folder, lock, `[init]` cleanup), `lock_process`, `cleanup_folders`, `VALIDATE_PROCESS_SECTION`. |
| `validate_process/process.py` | `process_stored` (here) and `process` (upload) share `_run`: the loop `check_stored → register → unzip → spdata → submit → email` + the final DB update. `_Flow` holds what differs: log words and the +1000 error codes. |
| `validate_process/check.py` | `check_stored`: infra checks (as `check`) + stored file exists, same size, same CRC32 (1 MiB chunks). |
| `validate_process/register.py` | Stored file (`cargo.pd.stored_file`): hard link (copy fallback) under the new ticket, then **insert** a new record. |
| `validate_process/email.py` | Revalidation recipients (below), texts `cargo.email_texts = "revalidatedFile_email"`. |

`unzip`, `spdata`, `submit` are the upload's, unchanged.

## Key decisions

- **New record** per revalidation; `process_version = "rv2026.11.06"` marks it (the `rv` prefix).
- **Runs as `app_user`**, the user responsible for starting it (`id_users` column comment): his folders, lock & `id_users`,
  so the received files grid/download (`UserFolders(id_users)`) finds the linked zip & report.
  Only the stored file is read from the sender's folder (`UserFolders(udf.id_users)`).
- **Report recipients**: SEP manager → to manager, cc adm (`report_email_cc`). No manager → to adm, no cc.
  No manager & no adm cc → to `app_user`. Disabled manager: warning only. Debug mode: always to `app_user`.
- **SEP data is current**: `id_spd` = SEP's current `spd_id`.
- **Never happened → NULL**: `a_received_at`, `c_check_started_at`.
- **Size/CRC32 mismatch or missing file → abort before insert** (no record, log only), because `vw_export_data_files`
  takes the newest record per SEP. The file becomes the SEP's current one only when `validated` (set by `submit.py`).
- **Hard link under the new ticket**: `stored_file_name = ticket_file_name` keeps downloads & export working.
- **Only the lock owner cleans up** (`lock_acquired`, the `finally`).
- **UI texts**: one section, `validateProcess`, for both entry points (`revalidateFileSuccess`, `revalidateFileNotValidated`,
  `revalidateFileError`, ...).

## Error codes

A revalidation's codes are the upload's **+ 1000** (eg check 225 → 1225): a code alone tells upload from revalidation,
the same in the message, the log and the DB.

| Where | Base | Task codes |
|---|---|---|
| `revalidate_file` | `REVALIDATE_FILE` (1100) | 11 not power · 12 no record · 13 no SEP · 14 manager lookup · 15 process data · 16 lock folder · 17 locked/bad lock · 18 cleanup · 19 exception during process |
| `check_stored` | `RECEIVE_FILE_CHECK` (210) + 1000 | as `check` + 14 missing file · 15 size · 16 crc32 · 18 exception |
| `register` | `RECEIVE_FILE_REGISTER` (230) + 1000 | 5 link/copy of the stored file · 6 insert |
| `unzip`, `spdata`, `submit`, `email` | their upload base + 1000 | as the upload |

## Not done (ideas)

1. **DB columns** `id_source_udf`, `spd_crc32`, `spd_edited_at`: link a revalidation to its source record, and tell
   whether the SEP's spatial data changed since.
2. **"All" SEPs** (Validar Todos): dropped 2026-11-30 (Miguel + Mauro), it needs a background job (request timeout).

---
<small>_eof_</small>
