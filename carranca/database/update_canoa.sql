-- update_canoa.sql
-- Pending DB changes, to apply first on canoa_dev, then on canoa (production).
-- Only PENDING sections live here: after a deploy has applied them to both schemas, they leave the
-- file (git history keeps them; the last full versions are 0cda2dd (β 6.18) and 9fe2a71 (β 6.19)).
--
-- Schema-independent: no `canoa.` prefixes. Set the target schema below, in the
-- `set search_path` line and in the guard's `expected`; a mismatch stops the script.
-- Unqualified names in the views are bound to it at creation time.
-- Run the whole script (DBeaver: Alt+X), not statement by statement.
-- Idempotent: it can run again on a DB that already has (part of) it.
-- Jinja placeholders in a text: write them [[name]] and wrap the text in replace(replace(.., '[[', '{{'), ']]', '}}');
-- DBeaver takes a literal {{name}} for a parameter to bind, and binding it overwrites the placeholder.
--
-- Equipe da Canoa -- 2026
-- mgd 2026-10-24
-- cSpell:ignore regclass appmenu mainmenu ltimos estrat gicos

set search_path to canoa_dev;  -- ⚠️ canoa_dev for testing, canoa for production; same name in `expected` below
set canoa.app_version to '6.29';  -- ⚠️ the app version of this deploy: db_updates gets it, the check after commit compares it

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
-- 2026-12-10 Typo in the "not a ZIP" message (unzip.py task 2, error 242; revalidation 1242):
-- 'reconhecido com um arquivo zip' -> 'reconhecido como um arquivo zip', in every copy of the text
-- (sections receiveFile and revalidateFile today). Idempotent: a fixed text no longer matches.
-- ============================================================================

update ui_items
   set text = replace(text, 'reconhecido com um ', 'reconhecido como um ')
 where name = 'uploadFileZip_unknown'
   and text like '%reconhecido com um %';

-- ============================================================================
-- 2026-12-10 One section for both validation entry points: validateProcess = receiveFile + revalidateFile
-- (validate_file.py: upload, revalidate_file.py: revalidation, and the keys the shared modules of validate_process/*
-- return). Every key of both sections, copied after the typo fix above; the one conflict, uploadFileSuccess
-- (different texts), becomes validateFileSuccess (upload) and revalidateFileSuccess (revalidation).
-- The sections receiveFile and revalidateFile STAY until the new version is published (production still reads
-- them); then a cleanup deletes both (.tech-control/claude-mgd-fixes.md, job b).
-- ============================================================================

insert into ui_sections (id_locale, name, title)
select loc.id, 'validateProcess', 'Valida&ccedil;&atilde;o e revalida&ccedil;&atilde;o de arquivos'
  from ui_locales loc
on conflict do nothing;

-- receiveFile: every key, uploadFileSuccess as validateFileSuccess
insert into ui_items (id_section, name, text, description)
select vp.id, case when itm.name = 'uploadFileSuccess' then 'validateFileSuccess' else itm.name end, itm.text, itm.description
  from ui_sections vp
  join ui_sections src on src.name_lower = 'receivefile' and src.id_locale = vp.id_locale
  join ui_items itm on itm.id_section = src.id
 where vp.name_lower = 'validateprocess'
on conflict (id_section, name) do update set text = excluded.text
 where ui_items.text is distinct from excluded.text;

-- revalidateFile: the keys receiveFile does not have (the shared ones are identical), uploadFileSuccess as revalidateFileSuccess
insert into ui_items (id_section, name, text, description)
select vp.id, case when itm.name = 'uploadFileSuccess' then 'revalidateFileSuccess' else itm.name end, itm.text, itm.description
  from ui_sections vp
  join ui_sections src on src.name_lower = 'revalidatefile' and src.id_locale = vp.id_locale
  join ui_items itm on itm.id_section = src.id
 where vp.name_lower = 'validateprocess'
on conflict (id_section, name) do nothing;

-- check: every key of both sections is in validateProcess (a missing one stops the script: rollback)
do $$
declare
  missing text;
begin
  select string_agg(distinct src.name_lower || '.' || itm.name, ', ') into missing
    from ui_items itm
    join ui_sections src on src.id = itm.id_section and src.name_lower in ('receivefile', 'revalidatefile')
   where not exists (
         select 1
           from ui_items vpi
           join ui_sections vp on vp.id = vpi.id_section and vp.name_lower = 'validateprocess' and vp.id_locale = src.id_locale
          where vpi.name = case
                             when itm.name <> 'uploadFileSuccess' then itm.name
                             when src.name_lower = 'receivefile' then 'validateFileSuccess'
                             else 'revalidateFileSuccess'
                           end);
  if missing is not null then
    raise exception 'update_canoa.sql: ERROR section [validateProcess] misses [%]. Nothing was applied (rollback).', missing;
  end if;
end $$;

-- ============================================================================
-- db_updates: one row per run of this script (table created by hand, 2026-11-12).
-- With each deploy: bump `canoa.app_version` at the top, and last_change (date of the newest section above) here.
-- ============================================================================

insert into db_updates (app_version, last_change, notes)
values (current_setting('canoa.app_version'), '2026-12-10',
        'uploadFileZip_unknown: typo "com um" -> "como um" (every section); new section validateProcess = receiveFile + revalidateFile');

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
