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
set canoa.app_version to '6.22';  -- ⚠️ the app version of this deploy: db_updates gets it, the check after commit compares it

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
-- 2026-12-03 Log files grid: menu Documentos › Ver últimos logs (power users), private/log_file_grid.py.
-- The section logFileGrid (the page's texts) and the menu item's strings (appMenu viewLogs, viewLogsTitle).
-- ============================================================================

insert into ui_sections (id_locale, name, title)
select loc.id, 'logFileGrid', 'Arquivos de log: os mais recentes, para baixar'
  from ui_locales loc
on conflict do nothing;

insert into ui_items (id_section, name, text, description)
select sec.id, itm.name, itm.text, itm.description
  from ui_sections sec
  join (values
    ('logFileGrid', 'pageTitle', 'Arquivos de Log', 'log_file_grid.py'),
    ('logFileGrid', 'formTitle', '&Uacute;ltimos Arquivos de Log', 'log_file_grid.py'),
    ('logFileGrid', 'colMetaInfo',
     '{"name": "Arquivo", "modified": "Modificado em", "size_kb": "Tamanho [kB]", "in_use": "Em uso"}',
     'grid columns: name, modified, size_kb, in_use (the app''s current log)'),
    ('logFileGrid', 'grdBtnDownload', 'Baixar', 'downloads the active row''s log'),
    ('appMenu', 'viewLogs', 'Ver &uacute;ltimos logs', 'main menu (templates/includes/main_menu.json.j2)'),
    ('appMenu', 'viewLogsTitle', 'Lista os &uacute;ltimos 50 arquivos de log, para baixar', 'main menu (templates/includes/main_menu.json.j2)')
  ) as itm (section, name, text, description) on sec.name_lower = lower(itm.section)
on conflict (id_section, name) do update set text = excluded.text
 where ui_items.text is distinct from excluded.text;

-- ============================================================================
-- 2026-12-03 Form titles that match their menu item (eg Setores Estratégicos › Edição: "Edição de Setores Estratégicos")
-- ============================================================================

update ui_items itm set text = v.text
  from ui_sections sec
  join (values
    ('sepGrid', 'formTitle', 'Edi&ccedil;&atilde;o de Setores Estrat&eacute;gicos'),
    ('sepGrid', 'pageTitle', 'Setores Estrat&eacute;gicos'),
    ('scmGrid', 'formTitle', 'Edi&ccedil;&atilde;o de Esquemas'),
    ('receivedFilesMgmt', 'formTitle', 'Envios e Resultados'),
    ('receivedFilesMgmt', 'pageTitle', 'Envios e resultados'),
    ('receivedFilesMgmt', 'formTitlePower', 'Envios e Resultados de <b>{0}</b>'),
    ('passwordChange', 'formTitle', 'Mudar Senha')
  ) as v (section, name, text) on sec.name_lower = lower(v.section)
 where itm.id_section = sec.id and itm.name = v.name
   and itm.text is distinct from v.text;

-- appMenu.userRole: a superscript + after the role marks a power user (adm, support); rendered per request with j_user
-- (`| safe`: the text is rendered with autoescape, an expression's HTML would show as &lt;b&gt;...)
update ui_items itm
   set text = replace(replace('Usu&aacute;rio&nbsp;[[ j_user.role ]][[ "<b><sup>+</sup></b>" | safe if j_user.power ]]', '[[', '{{'), ']]', '}}')
  from ui_sections sec
 where sec.id = itm.id_section and sec.name_lower = 'appmenu' and itm.name = 'userRole';

-- appMenu.mainMenu: the menu's JSON of an early version (2026-12-01), nothing reads it
delete from ui_items itm
 using ui_sections sec
 where sec.id = itm.id_section and sec.name_lower = 'appmenu' and itm.name_lower = 'mainmenu';

-- ============================================================================
-- db_updates: one row per run of this script (table created by hand, 2026-11-12).
-- With each deploy: bump `canoa.app_version` at the top, and last_change (date of the newest section above) here.
-- ============================================================================

insert into db_updates (app_version, last_change, notes)
values (current_setting('canoa.app_version'), '2026-12-03',
        'logFileGrid section + appMenu viewLogs (menu Documentos › Ver últimos logs); form titles match their menu items; userRole + for power users; appMenu.mainMenu deleted');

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
