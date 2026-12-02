-- Hub v0, second migration: event times on items, and the outputs table.
-- See docs/spec.md, "Next migration".

-- Calendar events need times, not just a due date.
alter table items
  add column starts_at timestamptz,
  add column ends_at   timestamptz;

-- current_items was created as `select i.*`, which Postgres expands to the
-- columns items had at the time. Re-create it so it carries the two new ones
-- (they come last, so `create or replace` is allowed; grants are kept).
create or replace view current_items with (security_invoker = true) as
select i.*
from items i
join (select source, max(id) as run from runs where status = 'ok' group by source) r
  on r.source = i.source and i.last_seen_run = r.run;

-- What agents produce. Owned here, append-only.
create table outputs (
  id          text primary key,                   -- the file's path in records/inbox/
  kind        text not null,                      -- 'brief'; later 'article', 'note'
  title       text not null,
  body        text not null,                      -- markdown
  produced_by text not null,                      -- the job's name
  produced_at timestamptz not null,
  tags        jsonb not null default '[]',
  ingested_at timestamptz not null default now()
);

alter table outputs enable row level security;
revoke all on outputs from anon, authenticated;

-- Insert only: append-only by permission, not by promise.
grant select, insert on outputs to hub_ingest;
create policy hub_ingest_select on outputs for select to hub_ingest using (true);
create policy hub_ingest_insert on outputs for insert to hub_ingest with check (true);
