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
   **Then issue #2** (scheduled AFTER MERGE): send a corrupt zip, then a good one; if the good one passes, mark
   open issue #2 (orphaned files) resolved in CLAUDE.md. DONE 2026-12-10 (242, then the same ZIP validated).
   2026-12-10 (β 6.27): step 4 done (`process` + `process_stored` share `_run`, `rv_process.py` deleted, revalidation
   codes +1000); **test 4 waits until the merge is done** (Miguel): a revalidation that fails `check_stored`
   (eg a stored file one byte longer) -> 1225 in the message and the log, no user_data_files row.
   **UI texts: shared section `validateProcess`** (Miguel, 2026-12-10; HOW to resolve the keys: discuss when needed,
   eg a `section` parameter on `set_msg_error`/`set_msg_fatal`, the entry point knows `process`'s keys are
   validateProcess's; revalidate_file's `_revalidate` mixes its own keys with process_stored's): the keys the shared
   `validate_process/*` modules return live once, in `validateProcess`; an entry's section keeps only its own keys
   (`uploadFileSuccess`, adapted per flow). Also there: "com" -> "como" in `uploadFileZip_unknown`. 7 keys now: `uploadFileZip_unknown`,
   `uploadFileZip_corrupted`, `uploadFileZip_extraction_error`, `spd_extract_error`, `receiveFileSubmit_error`,
   `uploadFileEmail_failed`, `uploadFileError`; step 5 adds `receiveFileAdmit_bad_lock`, `receiveFileException`.
   **CLEANUP PROCEDURE, after the version is published** (production on the new code): delete those keys' copies
   from sections `receiveFile` and `revalidateFile` (both schemas, via update_canoa.sql). Until then the copies stay:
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
i. **Log: dd-24 hour wall-clock time per line** (Miguel's design, 2026-12-04; after the merge): each line starts with
   `dd-hh:mm:ss.mmm`, dd = days since the log started (a log can live for days); today the first column is the
   elapsed time since start-up, minutes only (eg `21:30.937`), restarted at 0 by `process.py` for each validation,
   so a line's real time cannot be read (`common/Display.py` `elapsed()`). The log's first line gives the date:
   `sys|00-hh:mm:ss.mmm[i] 04-12-2026 Log started`.
   A validation prints its OWN elapsed time, between its tag and the colon: `002|00-18:08:37.742[i] [process] 0:06.718: ...`
   (the start in `cargo`, eg `cargo.elapsed()`, used by every module's tag). Why: today `process.py`/`rv_process.py`
   restart the clock of the SHARED `sidekick.display`, so while a validation runs every user's lines get its clock,
   and lines from several users cannot be read in order. The shared reset (`set_elapsed_output`) goes away.
   The start-up's tag too (Miguel, 2026-12-04): `sys|00-18:08:37.742[i] [init]: 0:00.000 System started.` (today
   `sys|0:00.000[i]  System started.`, stamped at `started` by `Display.print(at=)`, igniter.py `_start_fuse`).
   To decide: whether the console shows the same format.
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

---

## 2026-12-10 — β 6.27 revalidation merge step 4 (process); log texts; issue #2 resolved

1. **Revalidation merge, step 4:** `process.py` serves both flows: `process` (upload, same signature and return)
   and `process_stored` (revalidation, returns the cargo too) share `_run`, the module loop + the final
   `UserDataFiles.update`; `_Flow` holds what differs (log tag `[process]`/`[rv_process]`, words, error offset).
   `rv_process.py` deleted, `revalidate_file.py` calls `process_stored`.
2. **Revalidation error codes +1000** (`REVALIDATION_ERROR_OFFSET`): added where a module returns its error, so
   the message, the log and user_data_files get the same code (eg check_stored 225 -> 1225; exceptions 13xx).
3. **Log texts** reviewed (process, email, submit, unzip): "ended" (was "end"), "DB" (was "db"), the e-mail line
   shows the addresses only (was `[address,Name]`), submit names the expected report (it read as the file
   submitted), "unpacked into", `[submit]:` tag on the result-save error; the fatal "raised error code" line now
   comes first and also for a failure before `register` (it was missing there, eg 218).
4. **Issue #2 resolved** (CLAUDE.md): a tampered ZIP (242), then the same ZIP good: validated, folders cleaned.
---
