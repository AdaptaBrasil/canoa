# CLAUDE.md — Canoa
<!-- cSpell:ignore hhmm pyproject geopandas pyogrio jinja -->

> **This file is SHARED** (the team's, eg Mauro's Claude too): only about Canoa — stack, conventions, how to
> change the DB, how to deploy, open issues. **Nothing personal here.** Each developer keeps his own
> preferences in his own `~/.claude/CLAUDE.md` (Miguel's: `C:\Users\Miguel\.claude\CLAUDE.md`).
> Where to write what:
> - a rule of this codebase → **here**
> - how one person likes to work, his environment → **his own `~/.claude/CLAUDE.md`**

---

## About Canoa

**Canoa** is a Flask/Jinja2/PostgreSQL web application for AdaptaBrasil, deployed
on a Linux VM (production runs only on Linux; Windows is for development). Built by Miguel (SAtelier).

- **Stage:** Final — documentation and code quality pass.
- **Deployment:** on the VM `screen -r` → `Ctrl+C` → `git pull` → `../rema.sh` → `Ctrl+A D`; the VM pulls `master`.
  A deploy with DB changes: commit + push, back up the production schema
  (`canoa_pre-<hash7>_v<version>_<yyyymmdd-hhmm>.dump`), run `update_canoa.sql` on `canoa`, **then** pull on the VM.
- **Version:** `APP_VERSION` in `carranca/common/app_constants.py` (`7.xx`; `β 6.xx` until 2026-12-11), bumped with each commit.
- **Git convention:** `WIP:` prefix for work-in-progress commits.
- **Code style:** Black line-length 142 (`pyproject.toml`); Black mangles `.html.j2` — use the Better Jinja
  extension + `"formatOnSave": false` for those. Affirmative boolean names; commented-out code gets a
  `# yyyy-mm-dd <reason>` line above it.
- **Imports:** two groups, Python/libraries first, then the project's own (relative) imports. In each group the
  lines are sorted by the column of the word `import`, left to right (the length of the module path, a staircase);
  on a tie, the shorter text after `import` goes on top. Reorder a file's block only when its imports change anyway.
  ```python
  from .Cargo import Next_Cargo, Cargo
  from ...helpers.py_helper import is_str_none_or_empty, now
  from ...common.app_context_vars import sidekick
  from ...common.app_error_assistant import ModuleErrorCode
  ```
- **Text files:** working tree CRLF, git stores LF (`.gitattributes text=auto`); `.sh` files stay LF.

### Stack

| Layer | Technology |
|---|---|
| Backend | Flask, SQLAlchemy (Mapped/mapped_column), Flask-Login, Flask-Mail |
| Frontend | Jinja2 (`.html.j2` files), Bootstrap 5.3, Font Awesome 5, ag-grid (pinned 36.3.0) |
| Forms | WTForms (custom fields: `StrippedStringField`, `RestrictedStringField`) |
| DB | PostgreSQL |
| Spatial | geopandas, pyogrio, OpenLayers |

### Architecture Constants

- **All UI text lives in the DB** — no hardcoded strings in templates. Text is passed as template variables; macros receive text as parameters.
- **UI DB messages** use HTML entities for accented/special characters. All other contexts (emails, documents, code comments) use normal UTF-8.
  **UI texts are always HTML text**, also when Claude proposes them in a reply or a script:
  `N&atilde;o foi poss&iacute;vel ...`, never `Não foi possível ...`.
  `tools/encode-for-ui_items-table.py` converts a text. Left raw on purpose: the e-mail texts (kind `email`),
  `sepLogGrid.jsonOperation` (grid cells show plain text), `scmNewEdit.nameInputPattern` (a regex in an attribute).
- **URL sentinels:** `add="!--"`, `null="!~~"`, `show="!@@"`; `!@@_<code>` = show a grid on that row.
  Composite key separator is `_` (not `:`).
- **Error codes = module + step** (Miguel's design, and a gem: a user's "[Código 128]" points straight to the line,
  no need to reproduce the error): each module has a range in `ModuleErrorCode` (`common/app_error_assistant.py`,
  eg register 120..129, 128 = step 8), and its code counts its steps with `task_code += n  # N`.
  **Every review checks** that each step that can fail has its increment (code added later is where they go
  missing), that the highest step stays inside the range (register's step 10 would read as 130, the password
  change), and that the range comment next to the enum member (`# 1-09`) is up to date.

---

## Key Modules & Patterns

### ORM / SQLAlchemy

- `CanoaBase`: declarative base with `get_rows`, `get_row` (uses `session.get(cls, id)` for live ORM instances), `set_row` (calls `session.refresh` post-commit).
- `id` column consolidated into `CanoaBase`; `CanoaBaseView` overrides with `autoincrement=False`.
- Type aliases: `DBFilter = ColumnExpressionArgument[bool]`; `DBRecords[TModel]` for typed result objects.

### WTForms

- Mutable `render_kw` dict bug: never assign shared dicts at class level — reassign in `__init__` after `super().__init__()`.
- `disabled` fields lose data on `populate_obj` — use `readonly` + `bg-light` instead.
- Named `render_kw` family: `cls_render_kw`, `cls_render_kw_readonly`, `cls_render_kw_disabled`.
- `UnboundField` capture bug: `field_list` captures at class definition time; fix by reassigning in `__init__`.
- **Form security token:** every form built on `layouts/form.html.j2` (and the grids' cargo forms) sends a signed,
  4 h, user-bound token; every POST handler checks it with `js_form_sec_check()` (`expect_authenticated=False`
  for public forms) and on failure raises `AppStumbled(..., logout=True)`. Flask-WTF's CSRF is not used.

### UIDBTexts

- `set_msg_*` refactored into class methods.
- `DB_Texts_Args = Tuple | Dict | str | None`
- `require_str()` — strict variant with English fallback as self-reporting sentinel.
- Avoids shadowing builtins: `bool→get_bool`, `str→get_str`, `dict→data`.
- Lookup: current section first, then a common fallback section: `set_msg_error`/`fatal` → `secError`,
  `set_msg_success`/`info` → `secSuccess`, `set_msg_prompt` → current only.
- **One section per module:** each module (`.py` file) displays its messages from its own ui_db_texts
  section. `secSuccess` and `secError` hold only messages common to several modules (success, error/fatal).
- A success/fatal message makes the page show the message only (`display_msg_only`); a grid that must stay
  visible below its success message sets `display_msg_only = False` after it (sep_mgmt, sep_validate).
- `ui_defaults` (Jinja global, loaded from the DB at startup) holds shared texts (eg `closeButton`) —
  use it instead of hardcoding a string in a layout.
- Cache: Shift+click on "Sair" clears the UI texts cache and keeps the session.

### Main menu

- `templates/includes/main_menu.json.j2`: the menus' structure with a placeholder per text (`"{{name}}"`).
- The texts: strings of `ui_items`, section `appMenu`, one row each (`<key>`, tooltip `<key>Title`).
- `tools/main_menu_writer.py` (logic in `helpers/main_menu_helper.py`) writes `includes/main_menu.html.j2`
  (routes, conditions, the page's `active` menu and item) — run it after editing the JSON; don't edit the output.
- The Jinja global `main_menu_texts(j_user)` reads the strings (cached); a missing one shows `[name]`.

### Grids

- Every grid page builds its ag-grid with `static/js/canoa_ag_grid.js` (`CanoaAgGrid.create(Canoa.grid, {...})`);
  `layouts/grid.html.j2` writes `Canoa.grid` when the view passes `grid_rows`. Column kinds: text, int, percent,
  date/datetime (sized to their text), bool, right, center. Design: `docs/grid-generalization.md`.
- After an action the grid comes back on the row it came from, by code (`grid_active_code`; a page may name
  the code column with `grid_col_code`, eg sep_validate's `sep_id`).
- Static files carry `?v=<APP_VERSION>`: a changed js/css reaches the browsers with the version bump.

### DB Schema & Changes

- The code never names the schema; `search_path` selects it: `canoa` (production) or `canoa_dev`
  (`?options=-csearch_path%3Dcanoa_dev` in the URI). Navbar/dialog show the active DB; red on a
  mismatch (debug on live, or production on a copy) — cases table in `navigator.html.j2`.
- Pending DB changes go in `carranca/database/update_canoa.sql`: schema-independent, wrapped in a
  transaction, run whole (DBeaver Alt+X), first on `canoa_dev`, then on `canoa`.
  - Set the schema in **two** lines (`set search_path` and the guard's `expected`), and `canoa.app_version`
    (the deploy's version) once at the top; the script ends with `SUCCESS` or `ERROR` (checked after the commit).
  - Only pending sections live in it: once applied on both schemas they leave (git history keeps them).
  - Jinja placeholders in a text are written `[[name]]` + `replace(...)`: DBeaver binds a literal `{{name}}`.
- Views: `CREATE OR REPLACE VIEW` only accepts new columns at the END; unqualified names bind at
  creation time (set `search_path` first); dropping/recreating a view drops its grants — re-grant.

### Validate Process

- **Two entry points, one process:** `validate_file.py` (upload) and `revalidate_file.py` (a stored file) share every
  `validate_process/*` module: `entry_common.py` (process data, admit/lock, cleanup), `process.py` (`process` /
  `process_stored`, one loop), `check.py` (`check` / `check_stored`). One UI section, `validateProcess`.
  Revalidation error codes = the upload's + 1000 (eg 1225). Design: `docs/revalidation.md`.
- **`validated`:** column `user_data_files.validated`, set by `submit.py` (report ready and `report_tests > 0`);
  `vw_base_data_files` only exposes it. Not `error_code` (last failing step), not `validated_at` (stamped
  before the report is checked), not `validator_version` ("?" junk).
- Validator launchers (repo root): `run_validate.bat`/`.sh` run the real data_validate; `run_fake_validate.bat`/`.sh`
  are the fake (stdout JSON + fake pdf). `ValidateProcessConfig.dv_app.batch` picks one. `submit.py` rejects
  reports under 200 bytes.
- **Test switches** (code constants, ignored outside debug): `USE_FAKE_VALIDATOR`, `USE_FAKE_REVALIDATION`,
  `VALIDATE_PROCESS_DEBUGGING`, `USE_ALL_SEPS_FOR_POWER`, `KEEP_REPORT_NO_EMAIL` — see `docs/run-canoa.md`.

### Spatial Data (`spatial_data_file.py`)

- GeoPackage handling via `geopandas`/`pyogrio`.
- Weighted health score: invalid geometries 10, missing CRS 8, empty geometries 6, null values 4.
- CRC32 deduplication; JSON metadata in `file_data` column (`Mapped[str | None]`).
- `BytesIO` rule: never reuse cursor — always create two separate `BytesIO(bytes_data)` instances.
- `pyogrio.list_layers()` output wrapped in `pd.DataFrame`.
- Export type dispatch via `match` statement over `export_types`; data built into `data_dict` from JSON in `spd_data.file_data`.

### Processing Lock

- Sentinel file-based lock: `_validating.lock` with lazy TTL expiry (`entry_common.admit`); the entry points
  (`validate_file.py`, `revalidate_file.py`) release it and remove the user's work folders in a `finally`, only
  when they hold the lock.
- Integrates into existing `task_code`/`msg_exception` pattern.

### Auth & Security

- Password recovery, email verification via PL/pgSQL `BEFORE UPDATE` trigger (`new_token` local var, a clearance sentinel), `email_verified_at` managed exclusively at DB level.
- Login state reset: three-column Python approach (no sentinel column).

### UI Patterns

- Sleep veil: centered Bootstrap spinner overlay; download cookie polling (`download_ready` cookie, 300ms intervals).
- Password peek: press-and-hold visibility toggle; event delegation; Font Awesome FA5.
- CSS: `color-mix()`/brightness from `#144270` base; Bootstrap specificity fix via `:not(.btn-check)`; empty `.dlg-default {}` pattern; `dlg_cls_size` for modal sizing (between 576 and 991px `modal-lg`/`xl` take the window's width).
- Messages (`includes/backend-msg.html.j2`): plain `<p>` in the texts; the CSS keeps them close.
- Jinja: `{% block %}` conditions must go *inside* the block, not surrounding it. `jinja_helper.py` has duplicate ID detection, html5lib error detection, `jinja_pre_template`.
- Macro renamed `btn_submit → btn_send` (breaks false cognitive consistency).

### Review ledger (Claude)

- After a review or a real fix: an entry in `.tech-control/claude-mgd-fixes.md` (it leaves with its commit) and a seal
  line in `.tech-control/claude-certificate.txt` (`path|date|crc32|model_id`) for each `.py`/`.j2`/`.js` changed;
  `tools/check_claude_seals.py` (pre-commit hook) warns about stale seals. Never stamp the source files.

---

## Open Issues

| # | Description | Status |
|---|---|---|
| 1 | Flask-Login `current_user` becomes Anonymous in `sep_edit` after a redirect from `sep_grid` | Believed resolved (Miguel, 2026-07), not confirmed; treat as live if it recurs |
| 2 | Orphaned files after a failed unzip/submit break the next `data_validate` run | Resolved 2026-12-10: corrupt ZIP (242), then the same ZIP good, validated; both entry points clean up in a `finally` |
