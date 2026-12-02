# Hub

Matt's personal data layer. One place with a global view of everything he needs: code copies his tools (Todoist, Google calendar, records) into Supabase, agents add their outputs (starting with the daily brief), and views show it on phone and desktop.

How everything fits: [docs/model.md](docs/model.md). What the Hub is and why: [docs/prd.md](docs/prd.md). How it's built: [docs/spec.md](docs/spec.md). Who does what: [docs/agents.md](docs/agents.md). What's next: [docs/roadmap.md](docs/roadmap.md). Built as a ctl project.

## Working on it

- Ingest tests: `cd ingest && uv run pytest` (lint: `uv run ruff check .`).
- Migration checks on a throwaway Postgres (needs Docker): `supabase/tests/check_migration.sh`.
- Run by hand: Actions → Daily ingest → Run workflow, or `gh workflow run ingest.yml -R mattlim-fl/hub`.
- Results: the `runs` table (one row per source per run; failures carry a note) and the `current_items` view.
