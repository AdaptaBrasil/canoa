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
   **Then a real revalidation test** (asked 2026-12-02): after the merge, revalidate end to end with the REAL
   validator (`USE_FAKE_VALIDATOR = False`, `USE_FAKE_REVALIDATION = False`) and a stored file that matches its record
   (no `rv_check` size mismatch: real files, eg on canoa_dev with a copy of them, or on the VM): a new
   user_data_files row, `validated`, the report, the manager's email, and the grid back on the revalidated SEP.
   2026-12-03: a real revalidation already passed on production (receipt 2026-12-03_63FC, the current `rv_*` code):
   the reference the merged code must match.
   **Then issue #2** (scheduled AFTER MERGE): send a corrupt zip, then a good one; if the good one passes, mark
   open issue #2 (orphaned files) resolved in CLAUDE.md.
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

---

## 2026-12-03 — β 6.22 log link + [Ver últimos logs] (#100); log files no longer cut; power by role; titles

1. **Log link (#100, Mauro's idea):** the tech line's log name is a download link for power users
   (`private/log_file_download.py`, route `/log_file/<name>`: power check, name pattern, file exists). Plain name
   for everyone else. Callers: `receive_file`, `sep_validate`, `ups_handler` (lazy import, common/ -> private/).
2. **Documentos › Ver últimos logs (#100):** `private/log_file_grid.py` + template + `static/js/log_file_grid.js`;
   the 50 newest logs over 2.47 kB (start-up only), the current one always; columns name, modified, size [kB],
   in use; [Baixar] reuses the download. New grid kind `decimal` in `canoa_ag_grid.js` (+ test, + doc).
3. **Log files were cut** (since β 3.61): `RotatingFileHandler(maxBytes=10000, backupCount=1)` kept only the
   last ~20 kB of a run, the rest overwritten. Now `logging.FileHandler`: one complete file per start.
   Size/cleanup: Next jobs, e.
4. **Power by role only** (`AppUser.is_power = is_adm or is_support`): power was also granted by username
   (`"Mauro"`, `"Miguel"`); "Mauro" did not exist (Mauro is `mauro.assis`), anyone registering it became power.
5. **Placeholder entities:** `receive_file`'s SEP select showed `op&ccedil;&atilde;o` (JS `textContent`, since the
   β 6.19 entity conversion): `html.unescape` before it goes to the page.
6. **DB texts** (`update_canoa.sql`): section logFileGrid + appMenu viewLogs; form titles match their menu item
   (sepGrid, scmGrid, receivedFilesMgmt, passwordChange); userRole shows a superscript + for power users;
   the dead row appMenu.mainMenu deleted.
7. Log noise: `app_context_vars` no longer logs `_app_user` / `_jinja_user created` on every request.
---
