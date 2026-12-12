-- update_canoa.sql
-- Pending DB changes, to apply first on canoa_dev, then on canoa (production).
-- Only PENDING sections live here: after a deploy has applied them to both schemas, they leave the
-- file (git history keeps them; the last full versions are 0cda2dd (β 6.18), 9fe2a71 (β 6.19), 3506620 (β 6.29) and b8a0711 (β 6.30)).
--
-- Schema-independent: no `canoa.` prefixes. Set the target schema below, in the
-- `set search_path` line and in the guard's `expected`; a mismatch stops the script.
-- Unqualified names in the views are bound to it at creation time.
-- Run the whole script (DBeaver: Alt+X), not statement by statement.
-- After an ERROR the transaction stays open (aborted, SQL Error 25P02 on the next statement): run `rollback;`,
-- or set DBeaver › SQL Processing › Error handling to "Stop + rollback".
-- Idempotent: it can run again on a DB that already has (part of) it.
-- Jinja placeholders in a text: write them [[name]] and wrap the text in replace(replace(.., '[[', '{{'), ']]', '}}');
-- DBeaver takes a literal {{name}} for a parameter to bind, and binding it overwrites the placeholder.
--
-- Equipe da Canoa -- 2026
-- mgd 2026-10-24
-- cSpell:ignore regclass appmenu mainmenu ltimos estrat gicos

set search_path to canoa_dev;  -- ⚠️ canoa_dev for testing, canoa for production; same name in `expected` below
set canoa.app_version to '7.00';  -- ⚠️ the app version of this deploy: db_updates gets it, the check after commit compares it

begin;

-- guard: stops (rollback) when the schema in effect is not the expected one
do $$
declare
  expected constant text := 'canoa_dev';  -- ⚠️ same name as the set search_path line
begin
  if current_schema() is distinct from expected then
    raise exception 'update_canoa.sql: ERROR wrong schema [%], expected [%]. Nothing was applied (rollback).', current_schema(), expected;
  end if;
  -- pre-check: what the script needs, before it changes anything
  if to_regclass('db_updates') is null then
    raise exception 'update_canoa.sql: ERROR table [db_updates] is missing in schema [%]. Nothing was applied (rollback).', current_schema();
  end if;
  raise notice 'START db [%] schema [%] version [%]', current_database(), current_schema(),
               (select number from db_version order by id desc limit 1);
  raise notice 'Running... please wait. Success ends with a SUCCESS line. If the script stops with an ERROR, nothing was applied (rollback).';
end $$;

-- ============================================================================
-- 2026-12-11 Log files grid (Ver últimos logs): a summary of the log_files folder above the grid (log_file_grid.py,
-- an info msg, a list): {0} files, {1} kB, {2} the oldest's date; {3} the grid's rows (max LOG_FILES_SHOWN), {4} LOG_FILE_MIN_SIZE in kB;
-- {5} the logFolderBugs item, only when the folder has HTML bug reports (empty otherwise).
-- Idempotent: a second run rewrites the same texts.
-- ============================================================================

insert into ui_items (id_section, name, text)
select sec.id, itm.name, itm.text
  from ui_sections sec
 cross join (values
       ('logFolderInfo',
        '<ul><li>Pasta no servidor: {0} arquivos ({1} kB no total), desde {2}.</li>'
        || '<li>Exibindo os {3} mais recentes acima de {4} kB <small>(arquivos menores cont&ecirc;m apenas o log de inicializa&ccedil;&atilde;o)</small>.</li>'
        || '{5}</ul>'),
       ('logFolderBugs',
        '<li>P&aacute;ginas HTML com erros: {0} <small>(uma por usu&aacute;rio)</small>.</li>')
     ) as itm (name, text)
 where sec.name_lower = 'logfilegrid'
on conflict (id_section, name) do update set text = excluded.text
 where ui_items.text is distinct from excluded.text;

-- ============================================================================
-- db_updates: one row per run of this script (table created by hand, 2026-11-12).
-- With each deploy: bump `canoa.app_version` at the top, and last_change (date of the newest section above) here.
-- ============================================================================

insert into db_updates (app_version, last_change, notes)
values (current_setting('canoa.app_version'), '2026-12-11',
        'logFileGrid.logFolderInfo: the log_files folder summary above the grid');

commit;

-- ============================================================================
-- check, after the commit: the newest db_updates row must be this run's. When the transaction failed
-- (rolled back), the row is missing and this says so -- if the client still runs it after the error.
-- ============================================================================

do $$
declare
  expected constant text := current_setting('canoa.app_version');
  found text;
  found_at timestamptz;
begin
  select app_version, applied_at into found, found_at from db_updates order by id desc limit 1;
  -- recent too: an older row of the same version (a former run) must not pass for this one
  if found is distinct from expected or found_at < now() - interval '10 minutes' then
    raise exception 'update_canoa.sql: ERROR newest db_updates row is [%] from [%], expected [%] from now. The update was NOT applied (rollback).',
                    found, found_at, expected;
  end if;
  raise notice 'SUCCESS update_canoa.sql applied: schema [%] version [%], db_updates.app_version [%]', current_schema(),
               (select number from db_version order by id desc limit 1), found;
end $$;

-- eof
