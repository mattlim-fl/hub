-- Run after the migrations on a throwaway Postgres (see check_migration.sh).
-- Each block raises if the guarantee doesn't hold.
\set ON_ERROR_STOP on

-- hub_ingest can upsert through RLS, and current_items follows the last ok run.
set role hub_ingest;
insert into runs (source) values ('todoist');
insert into items (source, external_id, kind, title, last_seen_run) values ('todoist', '1', 'task', 'a', 1)
  on conflict (source, external_id) do update set title = excluded.title, last_seen_run = excluded.last_seen_run;
insert into items (source, external_id, kind, title, last_seen_run) values ('todoist', '1', 'task', 'b', 1)
  on conflict (source, external_id) do update set title = excluded.title, last_seen_run = excluded.last_seen_run;
update runs set status = 'ok' where id = 1;
reset role;
do $$ begin
  if (select count(*) from current_items) <> 1 or (select title from current_items) <> 'b' then
    raise exception 'upsert or current_items wrong';
  end if;
end $$;

-- A later failed run leaves the last good data in current_items.
set role hub_ingest;
insert into runs (source, status) values ('todoist', 'failed');
reset role;
do $$ begin
  if (select count(*) from current_items) <> 1 then raise exception 'failed run hid data'; end if;
end $$;

-- hub_ingest cannot delete, cannot touch other tables.
do $$ begin
  set local role hub_ingest;
  begin delete from items; raise exception 'delete allowed';
  exception when insufficient_privilege then null; end;
  begin create table nope (x int); raise exception 'create allowed';
  exception when insufficient_privilege then null; end;
end $$;

-- The API roles see nothing.
do $$ begin
  set local role anon;
  begin perform 1 from current_items; raise exception 'anon can read current_items';
  exception when insufficient_privilege then null; end;
  begin perform 1 from items; raise exception 'anon can read items';
  exception when insufficient_privilege then null; end;
  begin perform 1 from outputs; raise exception 'anon can read outputs';
  exception when insufficient_privilege then null; end;
end $$;

-- Migration 2: current_items carries the event times, and stays security_invoker.
set role hub_ingest;
update items set starts_at = '2026-12-03 09:00+00', ends_at = '2026-12-03 10:00+00'
  where source = 'todoist' and external_id = '1';
reset role;
do $$ begin
  if (select starts_at from current_items) <> '2026-12-03 09:00+00' then
    raise exception 'current_items lacks starts_at';
  end if;
  if not exists (select 1 from pg_class where relname = 'current_items'
                 and 'security_invoker=true' = any(reloptions)) then
    raise exception 'current_items lost security_invoker';
  end if;
end $$;

-- outputs: hub_ingest can insert, skip duplicates and read; never update or delete.
set role hub_ingest;
insert into outputs (id, kind, title, body, produced_by, produced_at)
  values ('inbox/a.md', 'brief', 'A', 'body', 'test', now());
insert into outputs (id, kind, title, body, produced_by, produced_at)
  values ('inbox/a.md', 'brief', 'changed', 'x', 'test', now()) on conflict (id) do nothing;
reset role;
do $$ begin
  if (select title from outputs where id = 'inbox/a.md') <> 'A' then
    raise exception 'outputs row changed';
  end if;
  set local role hub_ingest;
  begin update outputs set title = 'B'; raise exception 'update allowed on outputs';
  exception when insufficient_privilege then null; end;
  begin delete from outputs; raise exception 'delete allowed on outputs';
  exception when insufficient_privilege then null; end;
end $$;

-- Migration 3: Matt's user reads everything, writes nothing; any other user reads nothing.
set request.jwt.claim.sub = '2af82c33-3130-42cd-8112-12164cb3a962';
set role authenticated;
do $$ begin
  if (select count(*) from items) = 0 or (select count(*) from current_items) = 0
     or (select count(*) from runs) = 0 or (select count(*) from outputs) = 0 then
    raise exception 'Matt cannot read the Hub';
  end if;
  begin insert into outputs (id, kind, title, body, produced_by, produced_at)
    values ('x', 'note', 'x', 'x', 'x', now()); raise exception 'Matt can insert outputs';
  exception when insufficient_privilege then null; end;
  begin update items set title = 'x'; raise exception 'Matt can update items';
  exception when insufficient_privilege then null; end;
  begin delete from runs; raise exception 'Matt can delete runs';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
set request.jwt.claim.sub = '00000000-0000-0000-0000-000000000001';
set role authenticated;
do $$ begin
  if (select count(*) from items) + (select count(*) from current_items)
     + (select count(*) from runs) + (select count(*) from outputs) <> 0 then
    raise exception 'another user can read the Hub';
  end if;
end $$;
reset role;
reset request.jwt.claim.sub;
set role anon;
do $$ begin
  begin perform 1 from current_items; raise exception 'anon can read current_items';
  exception when insufficient_privilege then null; end;
end $$;
reset role;

select 'migration checks passed' as result;
