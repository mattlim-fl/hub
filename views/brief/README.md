# Brief view

`index.html` is the page, published as a claude.ai artifact. It reads the Hub through the **Hub read** connector (project-scoped Supabase MCP, read-only) with one `execute_sql` query, refreshed every 5 minutes while open, and shows today (London): calendar events in time order, open Todoist tasks due today or overdue, the latest `kind: brief` output rendered from markdown, and when each ingest source last ran.

## Publishing

1. The connector's display name in claude.ai must be exactly `Hub read` (or change `SERVER` at the top of the script).
2. Publish `index.html`, then declare its one capability:
   `{"mcp": {"servers": [{"server": "Hub read", "tools": ["execute_sql"]}]}}`
3. Open it once and allow the connector when asked.

Republish whenever this file changes.

## Checked

- RLS: `supabase_read_only_user`, the role Hub read's queries run as, has `bypassrls` and `pg_read_all_data` on the Hub (checked 2 Dec), so it reads `outputs`, `runs` and `current_items` with no extra policy.

## Not checked from Claude Code

- The exact shape of `execute_sql`'s answer through the artifact runtime. The page accepts Supabase's usual text answer (JSON rows inside `<untrusted-data-…>` tags), a bare JSON array, or an object holding either. If it can't read the answer, it says so on the page rather than showing nothing.
- Whether the connector marks `execute_sql` as a write. If it does, the page falls back from a watch to a plain call every 5 minutes.
