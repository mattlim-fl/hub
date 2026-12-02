# Hub

Matt's personal data layer. Code pulls from his tools (Todoist, ctl records; later Notion and calendar) into one Supabase database each morning. The daily brief, a dashboard and agents read from it, read-only.

The spec is [docs/spec.md](docs/spec.md). Built as a ctl project.

## Working on it

- Ingest tests: `cd ingest && uv run pytest` (lint: `uv run ruff check .`).
- Migration checks on a throwaway Postgres (needs Docker): `supabase/tests/check_migration.sh`.
- Run by hand: Actions → Daily ingest → Run workflow, or `gh workflow run ingest.yml -R mattlim-fl/hub`.
- Results: the `runs` table (one row per source per run; failures carry a note) and the `current_items` view.
