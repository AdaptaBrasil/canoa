-- update_canoa.sql
-- Pending DB changes, to apply first on canoa_dev, then on canoa (production).
-- Only PENDING sections live here: after a deploy has applied them to both schemas, they leave the
-- file (git history keeps them; the last full versions are 0cda2dd (β 6.18), 9fe2a71 (β 6.19), 3506620 (β 6.29), b8a0711 (β 6.30)
-- and 2e94342 (7.00)).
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
-- 2026-12-11 Shift+Sair: one message, a list (signout_prompt.py, cache_flushed_prompt): the UI texts cache and data_validate's version.
-- cacheFlushed: {0} the cache's texts, {1} one of the dvVersion* texts (the code before this change shows it unformatted).
-- dvVersionChanged: {0} the previous version, {1} the current one; dvVersionSame: {0} the current one;
-- dvVersionNotRead: {0} APP_REFRESH_DV_INFO_MIN (the retry comes with the first page that shows the version after it).
-- Idempotent: a second run rewrites the same texts.
-- ============================================================================

insert into ui_items (id_section, name, text)
select sec.id, itm.name, itm.text
  from ui_sections sec
 cross join (values
       ('cacheFlushed',     '<ul><li>O cache interno com {0} textos da IU foi limpo.</li><li>{1}</li></ul>'),
       ('dvVersionChanged', 'Vers&atilde;o do data_validate atualizada: {0} &rarr; {1}.'),
       ('dvVersionSame',    'Vers&atilde;o do data_validate sem mudan&ccedil;a: {0}.'),
       ('dvVersionNotRead', 'N&atilde;o foi poss&iacute;vel confirmar a vers&atilde;o do data_validate, veja o log. Outra tentativa autom&aacute;tica ocorrer&aacute; ap&oacute;s {0} min.')
     ) as itm (name, text)
 where sec.name_lower = 'useruilogout'
on conflict (id_section, name) do update set text = excluded.text
 where ui_items.text is distinct from excluded.text;

-- ============================================================================
-- db_updates: one row per run of this script (table created by hand, 2026-11-12).
-- With each deploy: bump `canoa.app_version` at the top, and last_change (date of the newest section above) here.
-- ============================================================================

insert into db_updates (app_version, last_change, notes)
values (current_setting('canoa.app_version'), '2026-12-11',
        'userUiLogout: the data_validate version on Shift+Sair');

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
