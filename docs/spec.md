# Hub: spec v0

How the Hub is built. What it's for, and what counts as success, is in [prd.md](prd.md).

Status: 3 Dec 2026. Built: items, runs, outputs; Todoist, Google calendar, records, inbox and Notion inbox ingest; the morning schedule; the web app (`web/`) with the brief view; the daily brief writing to the Hub. Next: life projects off Notion (roadmap, Now). Built as a ctl project.

## Shape

```
Sources                    Data layer                            Views and readers
Todoist, Google calendar,  ingest (Python, GitHub Actions) →     web app on Netlify (Matt's login)
records                Supabase: items, outputs, runs   →    agents (Hub read connector)
Agent outputs (records/inbox/) ─┘
```

Nothing writes to the database except the ingest code. Agents never touch the database: they drop a file in the records repo's `inbox/`, or a row in the Hub inbox database in Notion if they can't push to GitHub, and ingest copies it in.

## Rules

1. **Sources stay the source of truth.** Data flows one way: source → Hub. Changes go back to the source, never into the Hub. No sync logic.
2. **Agent outputs are the Hub's own, and append-only.** One new file per output; nothing is edited or deleted.
3. **A small schema.** Three tables. Add a column only when a view needs it.
4. **Personal first.** Matt's store. Work content will be included, scoped later ([prd.md, Work](prd.md#work-from-january)); nothing filters it out for now.
5. **One writer.** The ingest code, through its own database role. Everything else reads: agents through a read-only connection, the web app through Matt's login with select-only row rules.
6. **A new source is one module and a view section.** If adding one needs more, the design is wrong.

## Repo layout

```
supabase/migrations/   schema, as versioned migrations
ingest/                Python (uv): one module per source, plus the writer
web/                   the web app (Vite + React), on Netlify
.github/workflows/     ingest: every 10 minutes through the morning, and by hand
docs/                  prd.md, spec.md
```

## Schema

### Built: `supabase/migrations/20261202000000_hub_v0.sql`

`items`, `runs`, the `current_items` view, RLS on with the API roles revoked, and the `hub_ingest` writer role (no login until Matt sets a password outside the repo; select, insert and update on `items` and `runs`, no delete). The migration is the source of truth for the details.

### Built: `supabase/migrations/20261202160000_events_outputs.sql`, what the PRD's v0 adds

```sql
-- Calendar events need times, not just a due date.
alter table items
  add column starts_at timestamptz,
  add column ends_at   timestamptz;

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
```

The migration also re-creates `current_items`: Postgres fixes a view's `select i.*` to the columns that existed when it was made, so without that the view would never carry the event times.

If the read-only connector can't read through RLS, add a select policy for its role rather than turning RLS off.

## Agent outputs: the inbox

The inbox lives in the records repo, not here: outputs are what's happening, and this repo is how things work. Ingest already checks the records repo out read-only, so it needs no new secret.

An agent writes one new markdown file per output and pushes it:

```
records/inbox/2026/12/2026-12-03T0648-daily-brief.md
---
kind: brief
title: Brief, Thu 3 Dec
produced_by: daily-brief
produced_at: 2026-12-03T06:48:00Z
tags: []
---
<the brief, in markdown>
```

Never edit or delete an existing file. The id is the file's path in the records repo (`inbox/2026/12/…md`). Ingest reads only files not already stored and inserts them (`on conflict do nothing`; hub_ingest has no update grant on `outputs`), so an edited file changes nothing. A file that doesn't parse is skipped and named in the run's note, not guessed at; the run stays `ok`, since outputs aren't tied to runs and nothing stored disappears. The format is in `inbox/README.md` in the records repo.

## Ingest

GitHub Actions (`.github/workflows/ingest.yml`): every 10 minutes from 05:00 to 09:59 UTC, so a new brief shows soon after it's written, and by hand. That window is also the daily run. A push in the records repo can't trigger this repo's workflow without another token; polling through the morning is simpler.

1. A `runs` row per source.
2. **Todoist** (built): open tasks, and tasks completed in the last 7 days, as `kind: task`. Read calls only.
3. **Google calendar** (built): today and the next 14 days from the calendar's secret iCal address, as `source: calendar`, `kind: event`, one row per instance (recurring events expanded, cancelled ones and ones Matt declined dropped: Google keeps declined invites in the secret feed though the app hides them, and the owner is read from the calendar ID in the address; all-day events run local midnight to midnight with `extra.all_day`). Links go to the day in Google Calendar: iCal gives no link to the event. Google's secret feed can lag the calendar by a few hours. One secret address per calendar; the dead "Personal" calendar isn't included.
4. **records** (built): checked out read-only. Each `change.md` as `kind: change` (template, stage, status, `needs_you`), and each project's newest pull note as `kind: pull_note`.
5. **Inbox** (built): new files in the records repo's `inbox/` into `outputs`.
6. **Notion inbox** (built): new rows in the Hub inbox database in Notion (Home › Life Planning) into `outputs`, id `notion/<page id>`. For Claude jobs that can't push to GitHub, the Cowork daily brief first. Each row: Title, Kind, Produced by, Tags, and the body as the page's one markdown code block; `produced_at` is Notion's creation time for the page, never a time the writer typed (a model can guess it); anything else is skipped and named in the run's note. Read with a Notion integration token that sees only that database.
7. Each run `ok` with `items_seen`, or `failed` with a note. A failed source keeps its last good data in `current_items`, and doesn't stop the others. The workflow fails visibly (GitHub emails) if any source failed.

Parsing is pure functions with fixture tests; only the edges touch the network.

**Secrets** (GitHub Actions):

| Secret | What | Scope |
|---|---|---|
| `HUB_DB_URL` | Connection string for `hub_ingest` (Supabase pooler) | the writer role only |
| `TODOIST_TOKEN` | Todoist API token | can't be read-only; the code only calls read endpoints. Known gap. |
| `GCAL_ICS_URL` | The calendar's secret iCal address | read-only by nature; treat as a password |
| `CTL_RECORDS_TOKEN` | Fine-grained GitHub token | read-only contents, `records` only |

## The web app

`web/`: Vite + React + TypeScript, hosted on Netlify, built from `main` on every push (`netlify.toml`). Phone first, installable to the home screen. Each view is a page in it; the first is the brief view.

**The brief view** shows, for today (London's):

- today's events from `current_items`, in time order
- tasks due today or overdue from `current_items`
- the latest `outputs` row with `kind: brief`, rendered from markdown and sanitised
- when each source last ran ok, so a stale or failed ingest is visible

It reads only. Links go to the source (the Todoist task; the calendar day).

**Login.** Supabase Auth, email code or link, once per device. Sign-ups are off once Matt's account exists, so there is only ever his. The session stays in the browser and refreshes itself, so he stays signed in. The app holds the project URL and the publishable key only (set in Netlify, not the repo); every read needs his login, and select-only row rules name his user alone. Auth settings live in `supabase/config.toml` and go out with `supabase config push`, which changes only what the file declares.

## The brief job

The existing Daily brief scheduled task (a Cowork task in Claude, so it keeps Matt's memory, writing style and a chat he can reply to) keeps doing what it does, and also adds the brief as a row in the Hub inbox database in Notion. Cowork tasks can't push to GitHub, so the records `inbox/` is for jobs that can. Week 1 it still sends a one-line push, now linking to the web app.

## Access

Hub read: `https://mcp.supabase.com/mcp?project_ref=nyixfpuwkxqbfjkzcxww&read_only=true&features=database` (project-scoped, queries run as a read-only Postgres user). Used by agents. The account-wide Supabase connector is never attached to anything Hub-related.

## Setup

- [x] Supabase project `hub` (id `nyixfpuwkxqbfjkzcxww`)
- [x] This repo
- [ ] Hub read connector in claude.ai (Matt), for agents
- [x] Netlify site from this repo, with `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` (Matt)
- [x] GitHub Actions secrets (Matt, after the migration creates `hub_ingest`)
- [ ] `NOTION_TOKEN` secret: a Notion integration shared with the Hub inbox database only (Matt)
- [ ] The brief job adds its brief to the Hub inbox database (Matt, from the chat)

## Open

- A GitHub ruleset on the records repo so scheduled agents can only add files under `inbox/` and their own project folders.
