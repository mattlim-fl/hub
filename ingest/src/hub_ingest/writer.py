"""The only code that writes to the Hub database. Connects as hub_ingest."""

import psycopg
from psycopg.types.json import Jsonb

from .models import Item

UPSERT = """
insert into items (source, external_id, kind, title, status, due, project, url, extra,
                   source_updated_at, starts_at, ends_at, last_seen_run)
values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
on conflict (source, external_id) do update set
  kind = excluded.kind, title = excluded.title, status = excluded.status, due = excluded.due,
  project = excluded.project, url = excluded.url, extra = excluded.extra,
  source_updated_at = excluded.source_updated_at, starts_at = excluded.starts_at,
  ends_at = excluded.ends_at, last_seen_run = excluded.last_seen_run
"""


class Writer:
    def __init__(self, db_url: str):
        # autocommit: each run row is visible as soon as it's written; the item upserts
        # and the "ok" mark share one explicit transaction. prepare_threshold=None keeps
        # it working through Supabase's pooler, which can't hold prepared statements.
        self.conn = psycopg.connect(db_url, autocommit=True, prepare_threshold=None)

    def start_run(self, source: str) -> int:
        row = self.conn.execute(
            "insert into runs (source) values (%s) returning id", (source,)
        ).fetchone()
        return row[0]

    def finish_ok(self, run_id: int, items: list[Item], note: str | None) -> None:
        """Upsert every item as seen by this run and mark it ok, all or nothing."""
        rows = [
            (i.source, i.external_id, i.kind, i.title, i.status, i.due, i.project, i.url,
             Jsonb(i.extra), i.source_updated_at, i.starts_at, i.ends_at, run_id)
            for i in items
        ]  # fmt: skip
        with self.conn.transaction(), self.conn.cursor() as cur:
            cur.executemany(UPSERT, rows)
            cur.execute(
                "update runs set status = 'ok', finished_at = now(), items_seen = %s, note = %s"
                " where id = %s",
                (len(items), note, run_id),
            )

    def finish_failed(self, run_id: int, note: str) -> None:
        self.conn.execute(
            "update runs set status = 'failed', finished_at = now(), note = %s where id = %s",
            (note, run_id),
        )

    def close(self) -> None:
        self.conn.close()
