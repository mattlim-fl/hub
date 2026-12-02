-- Hub v0: items, runs, current_items, and the hub_ingest writer role.
-- See docs/spec.md, "Schema v0".

create table items (
  source            text not null,                 -- 'todoist' | 'ctl'; later 'notion', 'calendar'
  external_id       text not null,                 -- the id in the source
  kind              text not null,                 -- 'task' | 'change' | 'pull_note'; later 'event', 'page'
  title             text not null,
  status            text,                          -- the source's own status, as given
  due               date,
  project           text,                          -- the source's project or area
  url               text,                          -- link back to the source of truth
  extra             jsonb not null default '{}',   -- anything else the source gives
  source_updated_at timestamptz,
  last_seen_run     bigint,                        -- the last run that saw it
  primary key (source, external_id)
);

create table runs (
  id          bigint generated always as identity primary key,
  source      text not null,
  started_at  timestamptz not null default now(),
  finished_at timestamptz,
  status      text not null default 'running',     -- running | ok | failed
  items_seen  int,
  note        text
);

-- What's true now: items the latest successful run of each source saw.
create view current_items with (security_invoker = true) as
select i.*
from items i
join (select source, max(id) as run from runs where status = 'ok' group by source) r
  on r.source = i.source and i.last_seen_run = r.run;

alter table items enable row level security;
alter table runs  enable row level security;

-- Supabase grants every new public table and view to anon and authenticated by
-- default. RLS already hides the rows; revoking as well means the API can't
-- even see the objects.
revoke all on items, runs, current_items from anon, authenticated;

-- The one writer. Created without login and without a password, so the repo
-- holds no secret. To switch it on, run once, outside this repo:
--   alter role hub_ingest with login password '<generated>';
-- (LOGIN is needed as well as the password.) Through the pooler, the username
-- is hub_ingest.<project ref>.
create role hub_ingest nologin;
grant usage on schema public to hub_ingest;
grant select, insert, update on items, runs to hub_ingest;

-- RLS applies to hub_ingest (it isn't the table owner), so it needs policies.
-- One per allowed command; there is deliberately no delete policy (and no delete grant).
create policy hub_ingest_select on items for select to hub_ingest using (true);
create policy hub_ingest_insert on items for insert to hub_ingest with check (true);
create policy hub_ingest_update on items for update to hub_ingest using (true) with check (true);
create policy hub_ingest_select on runs  for select to hub_ingest using (true);
create policy hub_ingest_insert on runs  for insert to hub_ingest with check (true);
create policy hub_ingest_update on runs  for update to hub_ingest using (true) with check (true);
