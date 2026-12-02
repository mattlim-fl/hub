# Hub roadmap

Status: 2 Dec 2026. ctl is proven enough to move on; its kinks are fixed as they come up. The Hub is now the main build.

## Now: v0, the brief in the Hub

Half built (PR #1: schema, Todoist and records ingest, the daily workflow). To finish:

1. Second migration: event times, the `outputs` table.
2. Google calendar as a source.
3. The inbox in `records/inbox/`, and ingest polling through the morning.
4. The brief job writes its output to the inbox.
5. The Hub web app (Netlify, Matt's login), with the brief view as its first page. Replaces the artifact plan (Matt, 2 Dec: "I think hub will just be a web app").

Done when: the PRD's success test (two weeks reading the brief in the Hub, nothing missing).

## Next: move the setup off Notion and general Claude chats

1. **Life-project record format.** A small `project.md` for life projects in `records`: goal, status, next step, waiting on, done when, check back on, who may act. Ingest learns to read it.
2. **Check-back dates that act.** `check_back_on` is a field in the project record; the Hub copies it, a `due_checks` view lists what's due, and the brief acts on it (chase, draft, ask). The database never acts itself.
3. **Projects out of Notion.** Move the Notion Projects database into `records`. Update the brief, shutdown, weekly review prep and harness check to read projects from the Hub.
4. **Rules out of Notion.** Move the Operating model into this repo beside `agents.md`. Ingest copies the rules into the database so every job reads them through Hub read. Until this lands, the Notion Operating model is still the live rule book.
5. **Weekly review prep as an output.** The prep goes to the inbox; Matt's own review stays in Notion.

## Later

- Muse: depends on what Muse can connect to (Matt to check). Fallback: Todoist both ways.
- Canonical memory: a folder in this repo that scheduled jobs and Claude Code read first. Conceptual for now.
- Views: articles, health, projects.
- Work in the Hub: scope what comes in and how (Matt, 2 Dec: it will be included). Busy blocks from January were the earlier idea.
- Actions from views, written back to the source.

## Accepted risks

- `records` holds sensitive life-project detail, and cloud jobs will write to it without ctl's guards. Accepted by Matt, 2 Dec 2026. The ruleset limiting where agents can write stays on the list, not urgent.
- The Todoist token can't be made read-only.

## Not ctl

Life projects don't use ctl: no loop, no templates, no guards. ctl acts only on projects it set up (they have ctl's `project.md` settings). Life projects just live alongside them in `records`.
