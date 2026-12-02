"""The only code that writes to the Hub database. Connects as hub_ingest."""

from collections.abc import Sequence

import psycopg
from psycopg.types.json import Jsonb

from .models import Item, Output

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

# Outputs are append-only: a row is never changed once stored. hub_ingest has no
# update grant on outputs, so a DO UPDATE here would fail rather than overwrite.
INSERT_OUTPUT = """
insert into outputs (id, kind, title, body, produced_by, produced_at, tags)
values (%s, %s, %s, %s, %s, %s, %s)
on conflict (id) do nothing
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

    def output_ids(self) -> set[str]:
        return {row[0] for row in self.conn.execute("select id from outputs")}

    def finish_ok(
        self, run_id: int, items: list[Item], note: str | None, outputs: Sequence[Output] = ()
    ) -> None:
        """Upsert every item as seen by this run, insert new outputs, and mark it ok,
        all or nothing. items_seen counts both."""
        rows = [
            (i.source, i.external_id, i.kind, i.title, i.status, i.due, i.project, i.url,
             Jsonb(i.extra), i.source_updated_at, i.starts_at, i.ends_at, run_id)
            for i in items
        ]  # fmt: skip
        output_rows = [
            (o.id, o.kind, o.title, o.body, o.produced_by, o.produced_at, Jsonb(o.tags))
            for o in outputs
        ]
        with self.conn.transaction(), self.conn.cursor() as cur:
            if rows:
                cur.executemany(UPSERT, rows)
            if output_rows:
                cur.executemany(INSERT_OUTPUT, output_rows)
            cur.execute(
                "update runs set status = 'ok', finished_at = now(), items_seen = %s, note = %s"
                " where id = %s",
                (len(items) + len(outputs), note, run_id),
            )

    def finish_failed(self, run_id: int, note: str) -> None:
        self.conn.execute(
            "update runs set status = 'failed', finished_at = now(), note = %s where id = %s",
            (note, run_id),
        )

    def close(self) -> None:
        self.conn.close()
