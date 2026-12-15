-- update_canoa.sql
-- Pending DB changes, to apply first on canoa_dev, then on canoa (production).
-- Only PENDING sections live here: after a deploy has applied them to both schemas, they leave the
-- file (git history keeps them; the last full versions are 0cda2dd (β 6.18), 9fe2a71 (β 6.19), 3506620 (β 6.29), b8a0711 (β 6.30),
-- 2e94342 and efce828 (7.00)).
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
-- cSpell:ignore regclass appmenu mainmenu ltimos estrat gicos passwordreset 

set search_path to canoa_dev;  -- ⚠️ canoa_dev for testing, canoa for production; same name in `expected` below
set canoa.app_version to '7.01';  -- ⚠️ the app version of this deploy: db_updates gets it, the check after commit compares it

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
-- 2026-12-15 the role TMP (Provisório), the lowest: the DB's default for a user the code gave no role
-- (RolesAbbr.Temporary knows it: start-up and login refuse an unknown abbr). Idempotent: inserts it, or renames
-- the row of a schema that got it as 'Temporário' (canoa_dev, 2026-12-15).
-- ============================================================================

insert into roles (name, description, abbr)
values ('Provisório', 'Recém-cadastrado, aguardando a aprovação de um administrador', 'TMP')
on conflict (abbr) do update set name = excluded.name, description = excluded.description
 where (roles.name, roles.description) is distinct from (excluded.name, excluded.description);

-- ============================================================================
-- 2026-12-15 users__on_ins_upd(), INSERT: the role TMP when the code gave none (on canoa by hand since 2026-12-14,
-- then with SEP), and a 6-digit verify token also stamps verify_email_sent_at (register.py saves the new user with
-- its token; without the date the e-mail hub took the token as expired and offered to send a new one).
-- The whole function, as carranca/database/functions/users__on_ins_upd.sql;
-- CREATE OR REPLACE keeps its owner, grants and trigger. Idempotent.
-- ============================================================================

CREATE OR REPLACE FUNCTION users__on_ins_upd()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
declare
	new_token text;
    is_setting_new_token bool;
	reset_recover_pw_token bool;
	new_recover_pw_token_is_empty bool;
begin

	-- -----------------------------------------------------------------------------------------
	-- /!\ Keep a copy of this file updated in carranca\database\functions\users__on_ins_upd.sql
    -- ------------------------------------------------------------------------------------------
    -- mgd version 2026.12.15

	-- mgd 2024-04-18
	-- keep email lowercase
	new.email := lower(new.email);

	-- if in insert: the role, check disabled and bye
	if (TG_OP = 'INSERT') then
		new.registered_at := now();
		if new.id_role is null then  -- 2026-12-15 the code gave no role: the lowest one (the code decides, the DB guarantees)
			new.id_role := (select id from roles where abbr = 'TMP');
		end if;
		if new.disabled then
			new.disabled_at := now();
		end if;
		-- 2026-12-15 registered with a verify token (register.py): its e-mail goes out now, stamp it in the same
		-- insert; without the date the e-mail hub took the token as expired and offered to send a new one
		if trim(coalesce(new.verify_email_token, '')) ~ '^[0-9]{6}$' then
			new.verify_email_sent_at := now();
		end if;
		return new;
	-- DELETE or TRUNCATE just go
	elsif (TG_OP <> 'UPDATE') then
		return new;
	end if;

	-- reset password if (bad columns names: recover_email_token => recover_pw_token
	reset_recover_pw_token := (new.recover_email_token is null) and (old.recover_email_token is not null);

	-- keep datetime of pw change
	if new.password is distinct from old.password then
		new.password_changed_at := now();
		reset_recover_pw_token := true; -- reset pw token if pw is changed
	end if;

	-- keep datetime of email change (1/2026 distinct)
	if new.email is distinct from old.email then
		new.email_changed_at := now();
		new.email_verified_at := null;
		reset_recover_pw_token := true;
	end if;

	-- keep datetime when the user was disabled
	if new.disabled and not old.disabled then
		new.disabled_at := now();
	elsif old.disabled and not new.disabled then
		new.disabled_at := null;
	elsif not new.disabled and new.disabled_at is not null then
		new.disabled_at := null;
	end if;


	-- keep verify email token date updated
	-- NOTE: this trigger fires on ANY update to the users row, not just ones about e-mail
	-- verification -- every branch below must check "distinct from old" before acting, or
	-- it'll misfire on an untouched-but-still-pending token from an unrelated column change.
	new_token := trim(coalesce(new.verify_email_token, ''));
    is_setting_new_token = new.verify_email_token is distinct from old.verify_email_token;

	if is_setting_new_token and (new_token ~ '^[0-9]{6}$') then
        -- new_token is a valid 6-digit token
        -- verification process has started, stamp when the email was sent.
	    new.verify_email_sent_at := now();
	    new.email_verified_at    := null;
	elsif old.verify_email_token is not null and (old.verify_email_token || '*' = new_token) then
		-- Add a * to the token to indicate me (the database) that the user successfully finished the email verification process.
	    new.email_verified_at    := now();
	    new.verify_email_sent_at := null;
	    new.verify_email_token   := null;
	elsif is_setting_new_token and new_token != '' then
		-- Invalid token, keep table row safe:
		new.verify_email_sent_at := null;
	    new.verify_email_token := null;
	elsif new_token = '' and old.verify_email_token is not null then
		-- token explicitly cleared to null/empty in this same statement
        -- and one used to exist
        -- -> sync sent_at to null too, so nothing pending is left dangling.
  		new.verify_email_sent_at := null;
	end if;


	-- a real login just happened -> clear any pending "forgot password" request
	if new.last_login_at is not null and new.last_login_at is distinct from old.last_login_at then
		reset_recover_pw_token := true;
		new.password_failures := 0;
	end if;

	-- keep datetime when the recover pw token was generated
	new_recover_pw_token_is_empty = (trim(coalesce(new.recover_email_token, '')) = '');
	if (old.recover_email_token is distinct from new.recover_email_token) and not new_recover_pw_token_is_empty then
		new.recover_email_token_at := now();
	elsif new_recover_pw_token_is_empty and new.recover_email_token_at is not null then
		-- sync recover_email_token_at with recover_email_token
		reset_recover_pw_token := true;
	elsif new_recover_pw_token_is_empty and new.recover_email_token is not null then
		-- clean garbage from recover_email_token
		reset_recover_pw_token := true;
	end if;
	-- TODO check min length of recover_email_token

	if reset_recover_pw_token then
		-- not needed any more
		new.recover_email_token := null;
		new.recover_email_token_at := null;
	end if;

	return new;
end;
$function$
;

-- ============================================================================
-- 2026-12-15 password reset's success message: the password was updated, not created (password_reset.py).
-- Idempotent: a second run rewrites the same text.
-- ============================================================================

update ui_items set text = 'A nova senha foi atualizada com sucesso.'
 where name = 'msgSuccess'
   and id_section = (select id from ui_sections where name_lower = 'passwordreset')
   and text is distinct from 'A nova senha foi atualizada com sucesso.';

-- ============================================================================
-- db_updates: one row per run of this script (table created by hand, 2026-11-12).
-- With each deploy: bump `canoa.app_version` at the top, and last_change (date of the newest section above) here.
-- ============================================================================

insert into db_updates (app_version, last_change, notes)
values (current_setting('canoa.app_version'), '2026-12-15',
        'role TMP; users__on_ins_upd: an insert without a role gets TMP, with a verify token stamps verify_email_sent_at; passwordReset: msgSuccess atualizada');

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
