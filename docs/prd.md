# Hub: PRD

Status: draft, 2 Dec 2026, from an interview with Matt. The how is in [spec.md](spec.md).

## Problem

Matt's Claude setup works: scheduled jobs run the daily brief, the shutdown, news and research. But it's clunky. Each job delivers to its own chat, data lives in Todoist, Google, Notion, Strava and ctl-records, and there's no single place to see what matters today. Each new need means another job and another place to look.

## What the Hub is

One platform with a global view of everything Matt needs, read on his phone or desktop. It grows by connecting things.

- **Sources stay the source of truth.** Todoist for tasks, Google for calendar, Strava for training, ctl-records for builds. The Hub copies from them.
- **Agents put their outputs into the Hub.** The brief, research articles, notes on training. These are the only data the Hub owns, and they're append-only.
- **Views, not apps.** A brief view, later a health view, a projects view, an articles view: thin pages over the same store. A new view is a page, not a product.
- **Read-only for now.** Actions (ticking off, re-dating, replying) stay in the original tools.
- **Personal, sealed.** No work data in v0. Work comes later, decided once at the firm.
- **Adding a source is small and repeatable:** one ingest module and a view section, not a project.

## Users

- **Matt**, reading. Phone first.
- **Agents**, writing their outputs in and reading the Hub for context, so nobody re-explains Matt's world.

## v0: the brief in the Hub

The morning brief lives in the Hub instead of a Claude chat.

The brief view shows, for today:
- the shape of the day: Google calendar events
- tasks due or overdue: Todoist
- anything time-sensitive: the brief's own judgement (slipping tasks, chases due, emails that need Matt)

Behind it:
- **Sources:** Todoist, Google calendar (personal), ctl-records.
- **Outputs:** the daily brief, written by the existing brief job.

## Success

Two weeks after v0 is live, Matt reads the brief in the Hub and has stopped relying on the Claude desktop notification. Nothing the chat brief used to show is missing.

## Later, roughly in order

1. **Articles.** Research jobs (e.g. the Australian housing market) and the news brief write into the Hub as articles.
2. **Health view.** Strava, plus Claude's notes on training.
3. **Projects view.** ctl Changes and Notion projects in one list.
4. **Work.** The work calendar and tasks: busy blocks, titles or nothing, decided once at the firm.
5. **Actions from views.** Tick off or re-date from the Hub, written back to the source tool, never into the Hub.

## Not doing

- Replacing Todoist, Strava, Notion or Google. The Hub copies; it doesn't compete.
- Editing data in the Hub.
- Gmail as a source. The brief reads email itself and writes what matters as output.
- Work data in v0.

## Open

- **Push or habit?** Week 1: a one-line push linking to the Hub. Drop it if Matt is opening the Hub anyway.
- **Name.**
