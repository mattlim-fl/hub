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
end $$;

select 'migration checks passed' as result;
