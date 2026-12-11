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
b. **Revalidation process, full review + merge**: `validate_process/*` shared by upload and revalidation,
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
j. **`[init]` "folder not found" warnings** (noted 2026-12-09, low priority): at the start of each validation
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
l. **Debug lines in the log file, in debug mode** (Miguel, 2026-12-10): today the start-up's "Messages printed"
   counts the DEBUG lines (eg `[¤] 11`), but the log file has none: `Sidekick._echo` sends them as `logger.debug`
   and the file takes INFO and up (`LOG_MIN_LEVEL = logging.INFO`, BaseConfig.py; `do_log_file`, `__init__.py`:404).
   Fix: pass `logging.DEBUG` to `do_log_file` when the app runs in debug mode; production stays INFO.

---

## 2026-12-10 — β 6.29 log in columns: day, time, kind, tag and a validation's own elapsed time (job i); Shift+Sair re-reads the validator's version

1. **Log line = 7 columns** `user|day|time|kind|tag|elapsed|message` (Miguel's design), eg
   `002|00d|21:32:25.079|i|check|0:00.017|The uploaded file [...] was successfully verified.`; every line has all of
   them (empty when none), the message last (a `|` in it only adds columns to its right). Excel/Calc: Delimited `|`.
   `day` = days since start-up (`00d`), `time` = wall clock; `kind` = the icon without brackets (i ▲ ! ¤ ×); `tag` = the
   module's leading `[tag]: `, moved out of the message. The first line gives the date: "System started on 10-12-2026."
2. **Console, the readable form:** `Canoa: 002 00d 21:32:25.079 [i] [check|0:00.017]: msg` (now with the user id).
3. **A validation's own clock** (`Display.set_process`/`restore_process`, a ContextVar: one per request): `process.py`
   `_run` starts it, the start-up's is `[init]` (igniter.py -> main.py). Before, `process.py` restarted the clock of the
   SHARED `sidekick.display`, so during a validation every user's lines got its clock. `set_elapsed_output` is gone
   (`set_clock_output`, main.py's count pieces).
4. **Fatal icon `[×]`** (was 🚨: an emoji, double width, shown in color or as a box by some fonts and by Excel).
5. **Sidekick:** the user id is computed once (`_user_id`, given to Display) for the console and the log; its "loading
   the user" guard is per thread (a class flag shared by every thread: a request's line could be dropped from the log
   while another request loaded its user); a line printed while the user loads gets `usr?`.
6. **Shift+Sair also re-reads the validator's version** (`DVInfo.refresh_now`, routes.py); the next page shows it.
   The automatic refresh (APP_REFRESH_DV_INFO_MIN) shares `_start_refresh`.
7. **Tested** (Miguel, 2026-12-10, canoa_dev): start-up and one upload, the log opened in LibreOffice Calc (`|` detected,
   52 lines, 7 columns each); the automatic refresh found 0.0.2-fake.
---
