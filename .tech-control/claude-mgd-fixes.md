# Claude ↔ Miguel — Fix Log

Narrative record of bugs Claude found/fixed while reviewing Canoa source files with Miguel.
Kept separate from the source files themselves (no docstring stamps) and separate from
`mgd-logbook.txt` (Miguel's own dev diary — not for this).

Hot and short: an entry lives here until its fix is committed, then it leaves (the git history of
this file keeps it). The "Still open" list at the end holds what a fix left pending.
Each file's CRC32 at time of fix is tracked in `claude-certificate.txt`, the tamper-evidence ledger.

---
## Next jobs (agreed 2026-11-12)

a. **Grid module** — DONE β 6.17 (2026-12-01): all 7 grids on `CanoaAgGrid`, restore-row-by-code, `bool` kind,
   #91 (ag-grid pinned to 36.3.0, object selection syntax), all browser-checked; see `docs/grid-generalization.md`.
   sep_validate restores by `sep_id` too (β 6.19).
b. DONE 2026-12-11 (step 6, docs: CLAUDE.md, README, pages-index, run-canoa, revalidation.md, log_user_sep-operations;
   the old UI sections deleted, β 6.30) -- **Revalidation process, full review + merge**: `validate_process/*` shared by upload and revalidation,
   the provisional `rv_*` files merged into the shared modules (`process(modules=)`), per the plan of
   2026-11-05 (`revalidate_file.py` mirrored on `receive_file.py`, section `revalidateFile`,
   `REVALIDATE_FILE = 1100`). Review first, merge second.
   2026-12-04 (β 6.23): steps 1-2 done, email and register merged (`rv_email.py`, `rv_register.py` deleted);
   next: 3 check, 4 process (+1000 error shift), 5 shared lock/cleanup, 6 delete `rv_*` + docs.
   **Then a real revalidation test** (asked 2026-12-02): after the merge, revalidate end to end with the REAL
   validator (`USE_FAKE_VALIDATOR = False`, `USE_FAKE_REVALIDATION = False`) and a stored file that matches its record
   (no `rv_check` size mismatch: real files, eg on canoa_dev with a copy of them, or on the VM): a new
   user_data_files row, `validated`, the report, the manager's email, and the grid back on the revalidated SEP.
   2026-12-03: a real revalidation already passed on production (receipt 2026-12-03_63FC, the current `rv_*` code):
   the reference the merged code must match.
   2026-12-10 (β 6.28): step 5 done (`validate_process/entry_common.py`); the `rv_*` files are all gone, so step 6
   is docs only (CLAUDE.md, README, pages-index, run-canoa, revalidation.md, log_user_sep-operations).
   **Then issue #2** (scheduled AFTER MERGE): send a corrupt zip, then a good one; if the good one passes, mark
   open issue #2 (orphaned files) resolved in CLAUDE.md. DONE 2026-12-10 (242, then the same ZIP validated).
   2026-12-10 (β 6.27): step 4 done (`process` + `process_stored` share `_run`, `rv_process.py` deleted, revalidation
   codes +1000); **test 4 waits until the merge is done** (Miguel): a revalidation that fails `check_stored`
   (eg a stored file one byte longer) -> 1225 in the message and the log, no user_data_files row.
   **UI texts: ONE section `validateProcess`** (Miguel, 2026-12-10, β 6.28): both entry points (validate_file.py,
   revalidate_file.py) and the keys the shared modules return use it; = receiveFile + revalidateFile, the
   conflict `uploadFileSuccess` -> `validateFileSuccess` / `revalidateFileSuccess`.
   **CLEANUP PROCEDURE, after the version is published** (production on the new code): delete the sections
   `receiveFile` and `revalidateFile` with their items (both schemas, via update_canoa.sql). Until then they stay:
   the old code in production still reads them.
c. **README.md, rewrite** (asked 2026-12-01): the repo's front page on GitHub, now that Mauro runs Canoa.
   Scope to agree first (eg what Canoa is, setup on Windows/Linux, validator launchers `run_validate.*` /
   `run_fake_validate.*`, deploy, links to `carranca/docs/`).
d. **Menu as data** — done 2026-12-01 (β 6.19), Miguel's design: `templates/includes/main_menu.json.j2` (renamed 2026-12-02, was `database/main_menu_struct.json`) is code, the structure with a
   placeholder for each text ("{{name}}"); the TEXTS are strings of ui_items, section `appMenu`, one row each (`<key>`, `<key>Title`),
   like every UI text. `tools/main_menu_writer.py` (logic in `helpers/main_menu_helper.py`) writes
   `includes/main_menu.html.j2` (routes, conditions, `active`; texts as `mm['name']`); the app fills `mm` with the
   Jinja global `main_menu_texts(j_user)` (get_section, cached, Shift+Sair refreshes; placeholders rendered; missing → [name]).
   `navigator_old.html.j2` deleted 2026-12-02; the row `appMenu.menuHeaders` deleted by the β 6.19 script.
e. **Log files: rotation + cleanup** (noted 2026-12-03, **scheduled: AFTER MERGE**; a GitHub issue of its own):
   2026-12-11 measured on the VM: 152 KB in 19 files (2026-11-11 to 12-10), ~5 KB a day -> **rotation dropped**;
   the cleanup stays, low priority (its pattern must also match the old `Canoa_2026-11-11_b9k74h.log.1`).
   first measure the VM's `log_files` sizes. Rotation: a new log each week (`TimedRotatingFileHandler` renames the
   old file, breaks the name pattern and `sidekick.log_filename`: not small). Cleanup: automatic at start-up in
   `do_log_file`, keep ~90 days (an error report can come weeks late), never the current log; preferred to a
   delete button on [Ver últimos logs].
f. **Firefox blink issue** (noted 2026-12-04, low priority, cosmetic; Firefox only): on a page change the page shows
   `body`'s `background-color` (`#814c17`, canoa.css) for an instant before `canoa_fundo.jpeg`.
   - Fixed 2026-12-04 (two causes on our side): static files had no cache lifetime, Firefox revalidated the image on
     every page (304) -> `static_cache` in `__init__.py` (max-age 7 days, endpoint `static` only); and the dialogs'
     Close went to `/login`, which redirected a logged user to `home` (2 trips, `NS_BINDING_ABORTED`) ->
     `dialog.html.j2` closes straight to `home`.
   - Still happens sometimes: Firefox paints the new page before it decodes the (cached) image; Chrome holds the old
     page until the new one is ready (paint holding). **To reproduce:** Firefox DevTools › Network, filter `fundo`;
     enter Canoa; on `/home` press F5 several times. The Transferred column goes: cached, cached, NS_BINDING_ABORTED,
     NS_BINDING_ABORTED, cached, cached, cached... and each NS_BINDING_ABORTED comes with a blink.
   - Last lever (cosmetic): `background-color` = the image's average color (pick it with the Firefox eyedropper), so
     the instant of plain color is barely visible. A Firefox bug report judged not worth it (likely known/by design).
g. **Upload › GD link error 223** (noted 2026-12-04, Miguel's test): four improvements.
   - The message: 223 = `download_public_google_file` task code 10 (the metadata request); Google answers 404 both for a
     missing file and for one not shared publicly. Proposal: `msg_id = "receiveFileAdmit_dl_not_found" if
     download_code == 10 else "receiveFileAdmit_bad_dl"` in `receive_file.py`, plus a `receiveFile` text: not found
     *or* not shared as "Qualquer pessoa com o link".
   - DONE 2026-12-09 (message only, `display_msg_only` in `_get_template` when `error_code > 0`) -- The page: after the error the upload form comes back with the SEP select **empty** (`_get_template` with
     `error_code > 0` only sets the tech line, `seps` stays `[]`). Either show the message only (`display_msg_only`)
     or still fill the SEPs, so the user can try again.
   - A Google document (2026-12-09, Miguel's test): a link to a Docs/Sheets file fails at task code **17** with
     `HttpError 403` on `?alt=media` (only files with binary content can be downloaded; a Google document is only
     exported) -> its own text: *"o link aponta para um documento do Google (Docs/Sheets), n&atilde;o para um arquivo;
     envie um ZIP"*.
   - The name in the message is the working name (`00212_2026-12-09_c9ia13_That's the ...`), not the cloud's name only.
   - Leftover downloads (2026-12-09): a failed cloud download, or a downloaded file rejected later (eg 218, not a
     ZIP), stays in `user_files/downloaded/<user>/` (the Google Sheets attempt left a 0-byte file); nothing removes
     it. The family of issue #2, in the downloads folder: remove the working file when the download or the process fails.
h. **user_data_files timestamps** (noted 2026-12-04, low priority): the trigger `user_data_files__on_ins_upd` stamps
   `registered_at`, `email_sent_at` and `error_at` with `now()`, the time the TRANSACTION started (eg `registered_at`
   ~3 s before `d_register_started_at`) -> `clock_timestamp()`; its function also names `canoa_dev.` (db_version,
   log_user_sep), the schema written in. Also: `g_email_started_at` is never written (the code writes
   `h_email_started_at`, a leftover column?); a revalidation leaves `a_received_at` and `c_check_started_at` empty
   (as the old `rv_*` code did).
j. DONE β 6.30 (debug lines, Miguel: the information can help) -- **`[init]` "folder not found" warnings** (noted 2026-12-09, low priority): at the start of each validation
   `[init]` logs `[▲] The intermediate process folder '.../data' was not found` (and `report`), because the previous
   run's `[exit]` already removed them: the normal case, so not a warning (info, or no line at all).
k. **Active users before a deploy** (noted 2026-12-09; **LAST: only once every other job is done**, Miguel): users close the tab instead of [Sair],
   and a tab close cannot be caught reliably (`pagehide`/`sendBeacon` fire on every page change too, and on a crash
   or sleep nothing fires). Instead, the last activity: every request stamps `user id -> time` (in memory, in the
   existing `after_request`, or a `last_seen_at` column); "active" = seen in the last N minutes (eg 15), shown on the
   debug info page or on [Ver últimos logs], to check before restarting the VM.
   Considered and rejected (2026-12-09): clearing the reset token by activity (`last_seen_at` > token time), as the
   trigger does on a real login: an old session alive on another PC would cancel a reset the user really needs.
   The token stays as is (it expires by itself). A `last_seen_at` column needs a throttle (eg once per 5 min).
l. DONE β 6.30 -- **Debug lines in the log file, in debug mode** (Miguel, 2026-12-10): today the start-up's "Messages printed"
   counts the DEBUG lines (eg `[¤] 11`), but the log file has none: `Sidekick._echo` sends them as `logger.debug`
   and the file takes INFO and up (`LOG_MIN_LEVEL = logging.INFO`, BaseConfig.py; `do_log_file`, `__init__.py`:404).
   Fix: pass `logging.DEBUG` to `do_log_file` when the app runs in debug mode; production stays INFO.
m. **7.01, small adjustments** (Miguel, 2026-12-14): gathered uncommitted, then ONE commit and all the tests at once.
   - DONE 7.01: the log's start-up line shows who started Canoa, "Started by `flask run` as user 'miguel'", a warning
     when it is `root` (`get_os_user` in `py_helper.py`, `main.py`).
   - DONE 7.01: `docs/file_structure.md` had two wrong names: `local-storage` -> `local_storage`, and `spatial_files` (repo
     root) -> `carranca/spatial_data`.
   - To do, with the 7.01 deploy: **a Linux user `canoa` runs Canoa** (Miguel, 2026-12-14), no password, no `sudo`, group
     `devs`; Miguel and Mauro keep their logins (`git pull`) and start it with `sudo -iu canoa`, then screen + `../rema.sh`.
     1. Write access: `data_tunnel`, `user_files`, `exported_data`, `carranca/log_files`, `carranca/spatial_data`, the SEP icons.
     2. Read access: the code, both `.venv`, `canoa_env_vars.txt`, `local_storage`.
     3. Stop Canoa, start it as `canoa`; test an upload, a revalidation and an export.
     4. **Another user asks for a confirmation** (Miguel): `rema.sh` says that the user is not `canoa` and waits for a
        yes, Enter = no. In `rema.sh`, not in Python: only where there is a terminal (a system service has none, it
        would wait forever), and VS Code is not affected. Without a terminal: warn and go on.
     5. **Canoa already running** (Miguel): `rema.sh` checks its port first (`ss -ltn`, `FLASK_RUN_PORT`) and, if it is in
        use, says so and stops, before the question of 4. Today the second Canoa goes through the whole start-up, logs
        "ready for the journey" and only then ends with "Port 5001 is in use".
     Docs to update: `run-canoa.md`, `screen-guide.md`, `file_structure.md`, the deploy steps in CLAUDE.md.
     Later: job n.
   - **Tests, together:**
     1. Start Canoa in VS Code: the line shows the Windows login. On the VM, after the deploy: `'miguel'`.
     2. VM: upload a ZIP by Google Drive link. The key's folder was named `local-storage` there, Canoa reads
        `local_storage`: renamed 2026-12-14, access only for its owner and `devs`.
     3. VM: user 010 validates again. Code 218 on 2026-12-14: `data_tunnel/0021a/report`, left there since 2025-10-17,
        had lost its `x`; fixed with `setfacl` on `data_tunnel` (group `devs`, also the default for new folders).
o. DONE 7.01 (later: #103, Setorista or Temporary) -- **New users cannot register + a security hole in `/register`** (found in the code 2026-12-14, while looking at Mauro's report, which turned out to be job p; FIRST, before m and n):
   - **SECURITY, urgent:** `register.py` does `User(**request.form)`, and `User.__init__` sets every field it gets: a
     request with an extra `id_role` (or `debug`, ...) registers a user with the role of its choice, even ADM. In
     production now (seen in the code, not tested). Fix: take only username, email and password from the form.
     Keep it out of public places (GitHub issues) until it is fixed.
   - **The error** (from the code and the DDL of 2026-07, still to confirm with Mauro's message): nobody sets
     `users.id_role`, `NOT NULL` without a default -> the insert fails, code 127.
   - **The new user's role: SEP** (Setorista) without any sector; never SPT, a power role (`AppUser.is_power`).
     A default in the DB alone is not enough: SQLAlchemy sends `id_role = NULL` explicitly, because the model does not
     know about the default. It takes the role set in the code, a `server_default` in `user.py`, or the trigger.
   - Later (proposed to Mauro, waiting): a role TMP, read-only (or a message + logout), and an administrator accepts the
     user (TMP -> the definitive role) or deletes it. `RolesAbbr.py` must know TMP before the DB has it.
p. DONE 7.01 -- **Password recovery: every link "expired"** (Beth, via Mauro, 2026-12-14; URGENT, with o): two bugs, tested in Python.
   1. `password_reset.py:27` `elapsed_hours(datetime.now(), time_stamp)`: the dates in the wrong order; a 3-minute
      link is -0.05 h and `0 <= hours <= 5` refuses it. Since a2dfadd (2026-04-11); before 04-02 it counted days and worked.
      The check runs only on the POST (the new password sent), so opening the link always looks fine.
   2. `py_helper.py:94` `elapsed_hours(when, since=datetime.now())`: the default is evaluated ONCE, at import (Canoa's
      start), so `password_recovery.__has_active_token` sees every token as active: a second request sends no e-mail.
      `add_hours` (line 89) has the same default.
   3. Three limits: the e-mail says 8 h (`EMAIL_RECOVER_TOKEN_EXPIRES_HOURS`), the reset accepts 5, a new request
      waits up to 24 (`timedelta(days=1)` in `__user_is_in_recovery_process`). One limit, from the config.
   - **Test** on canoa_dev before the fix (it should fail): request a link, open it, send a new password.
   - **Beth, after the deploy:** `update canoa.users set recover_email_token = null where email = '<hers>';` (the
     trigger clears the date too), then she requests a new link. Mauro set her `email_verified_at` by hand: harmless.
   - Until the deploy, a stopgap: `recover_email_token_at = now() + interval '5 hours'` makes her current link work
     for 5 h (the reversed calculation); never more than 5.
n. **Canoa as a system service** (noted 2026-12-14; after job m, it needs the user `canoa`): systemd starts it with the VM and
   again after a crash, as `canoa`, without `screen`; stop/start/restart with `systemctl`, the console with `journalctl`.
   The unit must run `rema.sh` from `canoa/carranca` (its paths are relative). Deploy: `git pull` + restart the service.
q. **Junk folder hint** (Miguel, 2026-12-15; 7.02): Outlook put Canoa's e-mail (a gmail.com sender, Gmail's SMTP) in the
   junk folder. One sentence, eg "Se n&atilde;o encontrar o e-mail, verifique a pasta de spam/lixo eletr&ocirc;nico.", in the
   three "e-mail sent" messages: registration (the code), password recovery (the link), the e-mail check. One per section.
r. **Local e-mail links** (noted 2026-12-15): `.vscode/launch.json` sets `CANOA_SERVER_EXTERNAL_HOST` to production, so a
   reset link sent by a local Canoa (`canoa_dev`) opens production, where its token does not exist. Proposal: in the
   "Canoa" configuration `CANOA_SERVER_EXTERNAL_SCHEME` http, `_HOST` 127.0.0.1, `_PORT` :5000; check `_check_external_host`'s
   warning in Development. The file is shared (Mauro gets it too).

---

## 2026-12-23 — 7.03: test switches `USE_ALL_SEPS_FOR_POWER` and `KEEP_REPORT_NO_EMAIL` (debug only); `report_email_cc` fix

1. **`USE_ALL_SEPS_FOR_POWER`** (`app_context_vars.py`): in debug an adm/support user gets every SEP (`get_sep_list`),
   eg to upload for a SEP managed by another user without moving it (Mauro, a report of `Canoa/tttt tetet`, bethgoltz).
2. **`KEEP_REPORT_NO_EMAIL`** (`ValidateProcessConfig`, `email.py` step 2): in debug no report e-mail, the pdf is copied to
   `LOG_FILE_PATH` (`report_<yyyymmdd-hhmmss>_<name>`); `email_sent` stays unset. A failing copy is code 7 (2 + 5).
3. **Committed `False`**, and `USE_FAKE_VALIDATOR` too (master had it `True`): `True` only in a local copy.
   Documented in `docs/run-canoa.md` and CLAUDE.md.
4. **Fix, `report_email_cc`** (`ValidateProcessConfig`): it was set only when `CANOA_EMAIL_REPORT_CC` existed; without it
   `email.py` step 1 failed (`no attribute 'report_email_cc'`), every upload ended with code 276 (a PC without the variable;
   production has it). Now `""` by default (`RecipientsDic` takes an empty cc).
5. **Tested** (Mauro, 2026-12-22/23, canoa_dev, the real data_validate): SEP 56 (bethgoltz's) listed for mauro.assis,
   two uploads ended with code 0, the report pdf copied to `log_files`, no e-mail.

---

## 2026-12-22 — 7.02: no misleading `SQLALCHEMY_DATABASE_URI` error when `CANOA_DB_*` builds the URI

1. **`DynamicConfig.py`** (8f0cdff of `fix/db-uri-empty-warning`, raised by Miguel on PR #101, brought to master):
   an empty `CANOA_SQLALCHEMY_DATABASE_URI` with `CANOA_DB_HOST` set no longer logs "has no default value", because
   `_db_uri_from_params` builds the URI right after; without `CANOA_DB_HOST` the error is still shown.
   `get_envvar` moves to the module's imports.

---

## 2026-12-15 — 7.01: the first production bugs (register, password recovery), who started Canoa

1. **`/register`, security** (`register.py`): the new user is built from username, e-mail and password only; `User(**request.form)`
   took any field a crafted request added (eg `id_role`, `debug`). The three are cleaned as login reads them, so a password
   with spaces at its ends (saved raw, trimmed at login) no longer locks its user out.
2. **`/register`, the role**: `NEW_USER_ROLE = RolesAbbr.Setorista`, looked up by its abbr; without a role the insert failed
   (`id_role NOT NULL`, no default). Setorista or a new Temporary role: GitHub #103 (Mauro).
   **And the welcome e-mail** (code 128, an old bug hidden behind the missing role): after `set_row` the record's fields
   expire and its session is closed, so reading `new_user_rec.email` failed (the user saved, no e-mail);
   `set_row(..., return_fresh_row=True)` reads it again inside the session.
   **The terms checkbox** (`register.html.j2`) did not stop the registration: it is in the footer, outside the `<form>`,
   so the browser ignored its `required`; `form="{{ frm_data_entry_form_id }}"` ties it to the form.
   **The e-mail token after login** offered to send a new token: the trigger `users__on_ins_upd` stamped
   `verify_email_sent_at` only on UPDATE, so the token saved by the register's INSERT had no date and the hub
   took it as expired; now an INSERT with a 6-digit token stamps it too (update_canoa.sql, 7.01).
   **The DB guarantees a role** (Miguel: the code decides, the DB guarantees): the new role TMP (Temporário), the lowest,
   is the trigger's default when the code gives none (on canoa by hand since 2026-12-14, with SEP); `RolesAbbr.Temporary`.
3. **Password recovery** (Beth's report): `elapsed_hours`/`add_hours` (`py_helper.py`) took a `datetime.now()` default,
   evaluated once at import (a second request sent no e-mail: the token looked active forever); `password_reset.py`
   passed the dates reversed (every link "expired"); one limit, `EMAIL_RECOVER_TOKEN_EXPIRES_HOURS` (8 h), for the e-mail,
   the reset and a new request (were 8, 5 and 24 h). A token without a date counts as expired.
4. **`CanoaBase.get_rows`** (`base.py`): a negative id (an invalid code, `to_id` gives -1) returned the whole table; now no rows.
5. **The start-up line names the OS user** (`main.py`, `get_os_user` in `py_helper.py`): `as user 'miguel'`, a warning for
   `root` (with `sudo by '<login>'`).
6. **E-mail subject with an entity** (`smtp_helper.py`): "Bem-vindo &agrave; Canoa!": the register section's e-mail texts
   use HTML entities, which only the HTML content renders; the subject and the plain text body are unescaped now.
   Still open: `gmail_api_helper.py` has the same gap (production uses SMTP).
   **The reset dialog is wider** (`password_recovery.html.j2`: `dlg-width`, ~700 px; `frm-width` has no CSS, Bootstrap's 500 px).
7. **Docs:** `file_structure.md`, the folder names `local_storage` and `carranca/spatial_data`.
8. **VM, by hand (2026-12-14):** `data_tunnel` permissions (group `devs`, default ACL), its leftovers removed;
   `local-storage` renamed `local_storage` (the Google Drive key was never found), closed to other logins.
9. **TMP users see only Documents and User** (Miguel, #103): `AppUser.is_temp` (role `TMP`), `JinjaUser.temp`;
   a menu now takes `if` like an item (`main_menu_helper.py`), Validation, Strategic Sectors and Spatial Data get
   `"if": {"temp": false}`, menu regenerated; `abort_if_temp_user()` (403) in the 7 routes open to any logged user
   (`sep_grid`, `sep_log_grid`, `sep_edit`, `spd_grid`, `receive_file`, `received_files_mgmt`, `received_file_download`);
   the power-only routes already refuse TMP (not power). **Tested** (Miguel, 2026-12-15, canoa_dev: the User menu only).
10. **`grid_route`'s types** (`routes.py`): `Call_Args` (`str | None` -> `Jinja_Rendered`) matched neither the grids nor the
   downloads (8 Pylance errors); now `Grid_Show` (`str` -> `Jinja_Rendered`) and `Grid_Download | None` (`str` -> `Flask_Response`),
   `scm_grid` passes `None` (was `""`, a download there would have called a string). Pylance: 0.
---

## 2026-12-11 — 7.00 out of β; `CANOA_SECRET_KEY` mandatory in production; folder summary on [Ver últimos logs]

1. **Version without the β** (Miguel): `APP_VERSION = "7.00"`; `static_route` uses it as is (`?v=7.00`). Old records keep `β 6.xx`.
2. **`SECRET_KEY`** (`DynamicConfig.py`): only Development computes a default; Production and Stage take it from
   `CANOA_SECRET_KEY`, without it the start-up stops with `Missing: [SECRET_KEY]` (the mandatory-keys check never fired
   before: the default always filled the key). On a new server: `openssl rand -hex 32`, in `canoa_env_vars.txt`, never in git.
   Tested: the three modes, with and without the variable.
3. **[Ver últimos logs], a summary above the grid** (`log_file_grid.py`): the folder's files, size and oldest date (from the
   log's name: Linux has no 'easy' creation date), the grid's rows and minimum size, the HTML bug reports when there are any.
4. **DB:** `logFileGrid.logFolderInfo` and `logFolderBugs`, applied on canoa_dev and canoa (2026-12-11).
5. **Shift+Sair shows data_validate's version** (Miguel's design: keep the current one, read again, compare):
   `DVInfo.read_again` (was `refresh_now`) waits up to 5 s for the lookup; the dialog is one message, a list: the cache and the
   version (changed, same, or not read: yellow). DB: `userUiLogout.cacheFlushed` (now a `<ul>`) and three `dvVersion*` texts.
6. **Tested** (Miguel, 2026-12-11, canoa_dev). **After the deploy:** one real revalidation on production (job b).
---
