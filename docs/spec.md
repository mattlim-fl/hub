# Hub: spec v0

A personal data layer. Code pulls from Matt's tools into one Supabase database every morning; the daily brief, a dashboard and any agent read from it. ctl is one of its sources and doesn't know it exists.

Status: spec, 2 Dec 2026. Built as a ctl project.

## Why

- One place to look, on phone and desktop.
- One brief across all agents, not one per job.
- Agent context in a store agents read, not in Notion pages nobody reads in full.

## Shape

```
Sources                 Data layer                          Consumers
Todoist, ctl records,   ingest (Python, GitHub Actions) →   daily brief (pushed)
later Notion,           Supabase: items, runs          →    dashboard (artifact page)
calendar                                                    agents (Hub read connector)
```

Claude is only ever a consumer. Nothing writes to the database except the ingest code.

## Rules

1. **A copy, never the source of truth.** Data flows one way: source → Hub. Changes go back to the source (Todoist, ctl, Notion), never into the Hub. No sync logic.
2. **A small schema.** Two tables. Add a column only when a consumer needs it.
3. **Sealed.** This is Matt's personal project's store. No client or firm data, not even titles. Work records from January live in the firm's systems.
4. **One writer.** The ingest code, through its own database role. Everything else reads through a read-only connection.
5. **Start with two sources and one consumer.** Todoist and ctl records; the daily brief. Add the dashboard only if the brief gets better.

## Repo layout

```
supabase/migrations/   schema, as versioned migrations
ingest/                Python (uv): one module per source, plus the writer
.github/workflows/     the daily ingest schedule
dashboard/             the dashboard page source, published as a claude.ai artifact (v1)
docs/                  this spec
```

## Schema v0 (first migration)

```sql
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
```

Nothing is deleted. An item that disappears from its source stops being seen and drops out of `current_items`.

The same migration creates the writer role, `hub_ingest`: select, insert and update on `items` and `runs`, nothing else, no delete. RLS has no policies for the public API roles, so the API exposes nothing. If the read-only connector can't read through RLS, add a select policy for its role rather than turning RLS off.

## Ingest v0

GitHub Actions, daily at 05:20 UTC (06:20 in winter, 07:20 in summer: before the 06:48 London brief either way). Also runnable by hand (`workflow_dispatch`).

1. Insert a `runs` row per source.
2. **Todoist:** open tasks, and tasks completed in the last 7 days. Upsert as `kind: task` with due date, project, and priority and labels in `extra`. Read calls only.
3. **ctl records:** check out `mattlim-fl/ctl-records` read-only. For each project there, upsert each `change.md` as `kind: change` (template, stage, status, `needs_you`) and the newest pull note as `kind: pull_note`. By ctl's sealing rule, only projects allowed in the personal store are in that repo.
4. Mark each run `ok` with `items_seen`, or `failed` with a note. A failed source leaves its last good data in `current_items`. One source failing doesn't stop the other.
5. The workflow fails visibly (GitHub emails on failure) if any source failed.

Parsing is pure functions with fixture tests; only the edges touch the network.

**Secrets** (GitHub Actions):

| Secret | What | Scope |
|---|---|---|
| `HUB_DB_URL` | Connection string for `hub_ingest` (Supabase pooler) | writes `items` and `runs` only |
| `TODOIST_TOKEN` | Todoist API token | Todoist tokens can't be read-only; the code only calls read endpoints. Known gap. |
| `CTL_RECORDS_TOKEN` | Fine-grained GitHub token | read-only contents, `ctl-records` only |

## Consumers

- **v0, daily brief.** Week 1: add one section from the Hub (ctl Changes that need Matt). Week 2: if the Hub's task counts match Todoist's, switch the brief's task sections to the Hub.
- **v1, dashboard.** A page in `dashboard/`, published as a claude.ai artifact, reading `current_items` through Hub read. Opens in the Claude app on the phone; installable as a desktop app on the Mac.
- **Agents.** Any chat or job with Hub read can answer "what's on my plate" without being told.

Hub read: `https://mcp.supabase.com/mcp?project_ref=nyixfpuwkxqbfjkzcxww&read_only=true&features=database` (project-scoped, queries run as a read-only Postgres user). The account-wide Supabase connector is never attached to anything Hub-related.

## Done for v0

The brief has run from the Hub for a week with nothing missing that it used to show, and at least one thing it couldn't show before.

## Setup

- [x] Supabase project `hub` (id `nyixfpuwkxqbfjkzcxww`)
- [x] This repo
- [ ] Hub read connector in claude.ai (Matt)
- [ ] GitHub Actions secrets (Matt, after the migration creates `hub_ingest`)

## Open

- Name.
- v1 sources: which Notion databases, and the Google calendar.
- Gmail: probably never as a source; the brief reads it directly.
- Muse: read access later, through Hub read only.
- Retention: keep everything until it's a problem.
