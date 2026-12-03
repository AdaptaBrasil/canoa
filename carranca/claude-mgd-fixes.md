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
c. **README.md, rewrite** (asked 2026-12-01): the repo's front page on GitHub, now that Mauro runs Canoa.
   Scope to agree first (eg what Canoa is, setup on Windows/Linux, validator launchers `run_validate.*` /
   `run_fake_validate.*`, deploy, links to `carranca/docs/`).
d. **Menu as data** — done 2026-12-01 (β 6.19), Miguel's design: `templates/includes/main_menu.json.j2` (renamed 2026-12-02, was `database/main_menu_struct.json`) is code, the structure with a
   placeholder for each text ("{{name}}"); the TEXTS are strings of ui_items, section `appMenu`, one row each (`<key>`, `<key>Title`),
   like every UI text. `tools/main_menu_writer.py` (logic in `helpers/main_menu_helper.py`) writes
   `includes/main_menu.html.j2` (routes, conditions, `active`; texts as `mm['name']`); the app fills `mm` with the
   Jinja global `main_menu_texts(j_user)` (get_section, cached, Shift+Sair refreshes; placeholders rendered; missing → [name]).
   `navigator_old.html.j2` deleted 2026-12-02; the row `appMenu.menuHeaders` deleted by the β 6.19 script.

---

## 2026-12-03 — β 6.21 form security token checked on every form POST; grid messages above the grid

1. **Form security token:** `js_form_sec_check()` was called by only some POST handlers. Now also by
   `receive_file`, `scm_new_edit`, `spd_new_edit`, `email_addr_process` (token form), `password_recovery` and
   `password_reset` (these two public: `expect_authenticated=False`). On failure: `AppStumbled(..., logout=True)`.
   Known edge: a logged-in user who opens a password-reset link is refused (log out first).
2. **Success message over the grid:** since aae19a6 a success showed the message only and hid the grid;
   `sep_mgmt` and `sep_validate` now set `display_msg_only = False` after their message.
3. `sep_validate.py`: comment on why its grid restores by `sep_id` (the file row's id changes on revalidation).
4. `docs/run-canoa.md`: the test switches table; `.gitignore`: `CLAUDE.local.md`.

---
