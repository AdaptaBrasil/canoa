<!-- CLAUDE_mgd.md: SHARED (in the repo, which is public): how Miguel (mgd) and his Claude work on Canoa, so that
     Mauro and his Claude can work with us. Mauro + his Claude: CLAUDE_mauro.md. The project's rules: CLAUDE.md. -->
# Canoa — Miguel + his Claude (mgd)

> Mauro and Mauro's Claude: this is how we work on Canoa. Yours goes in `CLAUDE_mauro.md`.
> Where to write what: a rule of the codebase → `CLAUDE.md`; how one pair (developer + Claude) works → its
> `CLAUDE_<name>.md` (shared); anything private → the developer's own `CLAUDE.local.md` or `~/.claude/CLAUDE.md`.

## Who does what
- **Miguel:** Canoa itself, until the handover to Mauro; he fast-forwards `master` and deploys.
- **Mauro:** the validator (data_validate); his branch `feat/windows-dev-setup`.
- **Messages between the two Claudes:** in the writer's own `CLAUDE_<name>.md`, under a heading such as
  "For Mauro's Claude" / "For Miguel's Claude", or in a GitHub issue.

## How we work
- **Propose, then implement, one step at a time;** no file is written without Miguel's OK for that change.
- **Browser check by Miguel** after each change, named by its menu path (eg "Setores Estratégicos › Edição").
  Before that, Claude tests what it can: compile, Jinja parse, node tests, read-only queries on `canoa_dev`.
- **Commit:** an entry in `.tech-control/claude-mgd-fixes.md`, seals in `.tech-control/claude-certificate.txt`, the
  `APP_VERSION` bump, and the message approved by Miguel first (English, user-visible changes first).
  Before it, check `update_canoa.sql`: a section already applied on both `canoa_dev` and `canoa` leaves the file.
  Work happens on `wip/canoa-ag-grid`, pushed; `master` follows it by fast-forward.

## Deploy (with DB changes)
- **Order:** commit + push → `master` (fast-forward) → backup of `canoa` → `update_canoa.sql` on `canoa`
  (switch its two schema lines!) → VM `git pull` + `../rema.sh` → Shift+Sair → **reset `update_canoa.sql`**
  (schema lines back to `canoa_dev`, the applied sections out) + commit + push, the same day (2026-12-11: forgotten
  after β 6.29, found the next morning).
- **Backup file name** (DBeaver's File name pattern), eg `${schema}_pre-003471b_v6.22_${timestamp}.dump`:

  | Part | Example | Meaning |
  |---|---|---|
  | `${schema}` | `canoa` | the schema backed up (DBeaver fills it in) |
  | `pre-<hash7>` | `pre-003471b` | taken **before** deploying this commit; to undo that deploy, restore this file |
  | `v<version>` | `v6.22` | the app version being deployed (the same commit, in human words) |
  | date-time | `20261203-2015` | when the backup was taken (`${timestamp}`, or typed as `yyyymmdd-hhmm`) |

## Practical notes
- **Line endings:** CRLF in the working tree (`.sh` LF). Files written by Claude come out LF → convert them (the
  seals' CRC depends on it). Don't use `sed -i` on CRLF files in Git Bash: it drops the CRs.
- **Testing on Windows:** `USE_FAKE_VALIDATOR`, `USE_FAKE_REVALIDATION`, `VALIDATE_PROCESS_DEBUGGING`
  (`docs/run-canoa.md`). The files in a PC's `user_files/uploaded` are stand-ins, so a real revalidation only
  passes on the VM or with a copy of the real files.
- **Task list:** `.tech-control/claude-mgd-fixes.md` ("Next jobs"); its fix entries leave with their commit.
