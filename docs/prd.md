# Hub: PRD

Status: draft, 2 Dec 2026, from an interview with Matt. The how is in [spec.md](spec.md).

## Problem

Matt's Claude setup works: scheduled jobs run the daily brief, the shutdown, news and research. But it's clunky. Each job delivers to its own chat, data lives in Todoist, Google, Notion, Strava and records, and there's no single place to see what matters today. Each new need means another job and another place to look.

## What the Hub is

One platform with a global view of everything Matt needs, read on his phone or desktop. It grows by connecting things.

- **Sources stay the source of truth.** Todoist for tasks, Google for calendar, Strava for training, records for builds. The Hub copies from them.
- **Agents put their outputs into the Hub.** The brief, research articles, notes on training. Each is a new entry, never edited, which the Hub copies in: a file in the records repo's inbox, or for jobs that can't push to GitHub (Cowork tasks), a row in the Hub inbox database in Notion. The Hub owns nothing; it can always be rebuilt.
- **One web app, many views.** A brief view, later a health view, a projects view, an articles view: thin pages over the same store. A new view is a page, not a product.
- **Read-only for now.** Actions (ticking off, re-dating, replying) stay in the original tools.
- **Personal first, work later.** Work content will be included; what and how is scoped later. See [Work](#work-from-january).
- **Adding a source is small and repeatable:** one ingest module and a view section, not a project.

## Users

- **Matt**, reading. Phone first.
- **Agents**, writing their outputs in and reading the Hub for context, so nobody re-explains Matt's world. Who does what, and what each may touch: [agents.md](agents.md).

## v0: the brief in the Hub

The morning brief lives in the Hub instead of a Claude chat.

The brief view shows, for today:
- the shape of the day: Google calendar events
- tasks due or overdue: Todoist
- anything time-sensitive: the brief's own judgement (slipping tasks, chases due, emails that need Matt)

Behind it:
- **Sources:** Todoist, Google calendar (personal), records.
- **Outputs:** the daily brief, written by the existing brief job.

## Success

Two weeks after v0 is live, Matt reads the brief in the Hub and has stopped relying on the Claude desktop notification. Nothing the chat brief used to show is missing.

## Later, roughly in order

1. **Articles.** Research jobs (e.g. the Australian housing market) and the news brief write into the Hub as articles.
2. **Health view.** Strava, plus Claude's notes on training.
3. **Projects view.** ctl Changes and Notion projects in one list.
4. **Work busy blocks,** if the firm allows. See [Work](#work-from-january).
5. **Actions from views.** Tick off or re-date from the Hub, written back to the source tool, never into the Hub.

## Work (from January)

**Decided 2 Dec (Matt): work content will be included in the Hub, scoped later. Not a concern yet.** Nothing filters work items out today. The notes below are the earlier thinking, kept as input for that scoping, not rules.

- **Default:** nothing from work enters the Hub or any personal agent.
- **Busy blocks, later.** If the firm allows it, Outlook publishes the work calendar as availability only: times, no titles or attendees. The Hub reads that feed like any other source, and the personal brief shows "Work: busy 09:00–12:00". Muse gets the same feed and nothing more.
- **Two briefs.** A work brief lives in the firm's systems. The personal brief shows busy blocks only. Merging them would mean bringing work content across.
- **Lessons go into ctl, not the Hub.** Written by Matt, in general terms, with no client names or specifics.
- **ctl goes into work.** It's Matt's, published before he starts. Records for work projects stay in the firm's systems.
- **Skills and style go with Matt.** Work context doesn't come back into his personal Claude's memory.
- **This personal Claude account handles no work content,** including notes from client work, except in general terms.

To decide at the firm: whether calendar publishing is allowed, and whether anything beyond busy blocks is ever worth it.

## Not doing

- Replacing Todoist, Strava, Notion or Google. The Hub copies; it doesn't compete.
- Editing data in the Hub.
- Gmail as a source. The brief reads email itself and writes what matters as output.

## Open

- **Push or habit?** Week 1: a one-line push linking to the Hub. Drop it if Matt is opening the Hub anyway.
- **Name.**
