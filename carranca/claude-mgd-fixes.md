# Claude ↔ Miguel — Fix Log

Narrative record of bugs Claude found/fixed while reviewing Canoa source files with Miguel.
Kept separate from the source files themselves (no docstring stamps) and separate from
`mgd-logbook.txt` (Miguel's own dev diary — not for this).

Hot and short: an entry lives here until its fix is committed, then it leaves (the git history of
this file keeps it). The "Still open" list at the end holds what a fix left pending.
Each file's CRC32 at time of fix is tracked in `claude-certificate.txt`, the tamper-evidence ledger.

---
## Next jobs (agreed 2026-11-12)

a. **Grid module, propagate** (agreed 2026-11-30): `CanoaAgGrid` is in use on `sep_validate` (β 6.12) and `sep_log_grid`
   (β 6.14). Next, one page per step, each checked in the browser: `spd_grid` (first with `cargo`: the layout writes
   `cargo`/`cargoKeys`/`colCode` into `Canoa.grid`), `scm_grid`, `sep_grid`, `received_files_mgmt`, `sep_mgmt` last.
   Restore-row-by-code after `spd_grid`; #91 after the last one. Static files carry `?v=<APP_VERSION>` since β 6.13
   (`static_route`): a changed js/css reaches the browsers with the version bump.
b. **Revalidation process, full review + merge**: `validate_process/*` shared by upload and revalidation,
   the provisional `rv_*` files merged into the shared modules (`process(modules=)`), per the plan of
   2026-11-05 (`revalidate_file.py` mirrored on `receive_file.py`, section `revalidateFile`,
   `REVALIDATE_FILE = 1100`). Review first, merge second.

---
