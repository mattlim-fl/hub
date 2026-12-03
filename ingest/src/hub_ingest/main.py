"""Entry point: one run per source, each isolated from the other's failure.

The repo is public, so its Actions logs are too: stdout gets counts and error
types only. Details (titles, paths, messages) go to runs.note in the database.
"""

import os
import sys
import urllib.parse
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple, Protocol

from . import calendar, ctl_records, inbox, notion_inbox, todoist
from .models import Item, Output

SECRET_ENV = ("HUB_DB_URL", "TODOIST_TOKEN", "CTL_RECORDS_TOKEN", "GCAL_ICS_URL", "NOTION_TOKEN")
NOTE_LIMIT = 1000


class Fetched(NamedTuple):
    """What one source's fetch hands the writer."""

    items: list[Item]
    note: str | None = None
    outputs: Sequence[Output] = ()


Fetch = Callable[[], Fetched]


class RunWriter(Protocol):
    def start_run(self, source: str) -> int: ...
    def output_ids(self) -> set[str]: ...
    def finish_ok(
        self, run_id: int, items: list[Item], note: str | None, outputs: Sequence[Output] = ()
    ) -> None: ...
    def finish_failed(self, run_id: int, note: str) -> None: ...


def scrub(text: str, env: dict[str, str]) -> str:
    """Remove any secret value from text before it's stored, and cap its length."""
    secrets = {name: env.get(name) for name in SECRET_ENV}
    if env.get("HUB_DB_URL"):
        # A driver error can quote the password without the rest of the URL.
        secrets["HUB_DB_PASSWORD"] = urllib.parse.urlsplit(env["HUB_DB_URL"]).password
    for name, value in secrets.items():
        if value:
            text = text.replace(value, f"<{name}>")
    return text[:NOTE_LIMIT]


def run_source(writer: RunWriter, name: str, fetch: Fetch, env: dict[str, str]) -> bool:
    """Record one run for one source. Returns True if it ended ok."""
    try:
        run_id = writer.start_run(name)
    except Exception as exc:  # noqa: BLE001 - report and let the other source go ahead
        print(f"{name}: could not start a run ({type(exc).__name__})")
        return False
    try:
        got = fetch()
        note = scrub(got.note, env) if got.note else None
        writer.finish_ok(run_id, got.items, note, got.outputs)
        flag = ", see runs.note" if note else ""
        print(f"{name}: ok, {len(got.items)} items, {len(got.outputs)} new outputs{flag}")
        return True
    except Exception as exc:  # noqa: BLE001 - isolation is the point: record and move on
        print(f"{name}: failed ({type(exc).__name__}), see runs.note for run {run_id}")
        try:
            writer.finish_failed(run_id, scrub(f"{type(exc).__name__}: {exc}", env))
        except Exception as inner:  # noqa: BLE001
            print(f"{name}: could not mark run {run_id} failed ({type(inner).__name__})")
        return False


def fetch_todoist(env: dict[str, str]) -> Fetch:
    def fetch():
        token = env.get("TODOIST_TOKEN")
        if not token:
            raise RuntimeError("TODOIST_TOKEN is not set")
        return Fetched(todoist.fetch(token))

    return fetch


def fetch_calendar(env: dict[str, str]) -> Fetch:
    def fetch():
        url = env.get("GCAL_ICS_URL")
        if not url:
            raise RuntimeError("GCAL_ICS_URL is not set")
        return Fetched(calendar.fetch(url))

    return fetch


def fetch_ctl(env: dict[str, str]) -> Fetch:
    def fetch():
        items, skipped = ctl_records.collect(Path(env.get("CTL_RECORDS_DIR", "ctl-records")))
        if skipped:
            # Fail the whole run rather than mark it ok without these records: an ok run
            # would drop them from current_items silently. A failed run keeps the last
            # good ctl data visible and turns the workflow red.
            raise ValueError(f"{len(skipped)} unreadable: " + "; ".join(skipped))
        return Fetched(items)

    return fetch


def fetch_inbox(env: dict[str, str], writer: RunWriter) -> Fetch:
    def fetch():
        root = Path(env.get("CTL_RECORDS_DIR", "ctl-records"))
        outputs, skipped = inbox.collect(root, writer.output_ids())
        # Unlike ctl, a bad file doesn't fail the run: outputs aren't tied to runs, so
        # nothing already stored disappears. The skip is named in the note instead.
        note = f"{len(skipped)} skipped: " + "; ".join(skipped) if skipped else None
        return Fetched([], note, outputs)

    return fetch


def fetch_notion_inbox(env: dict[str, str], writer: RunWriter) -> Fetch:
    def fetch():
        token, database = env.get("NOTION_TOKEN"), env.get("NOTION_INBOX_DB")
        if not token or not database:
            raise RuntimeError("NOTION_TOKEN or NOTION_INBOX_DB is not set")
        outputs, skipped = notion_inbox.fetch(token, database, writer.output_ids())
        # As with the file inbox: a bad row is named, not fatal.
        note = f"{len(skipped)} skipped: " + "; ".join(skipped) if skipped else None
        return Fetched([], note, outputs)

    return fetch


def run_all(writer: RunWriter, env: dict[str, str]) -> int:
    results = [
        run_source(writer, "todoist", fetch_todoist(env), env),
        run_source(writer, "calendar", fetch_calendar(env), env),
        run_source(writer, "ctl", fetch_ctl(env), env),
        run_source(writer, "inbox", fetch_inbox(env, writer), env),
        run_source(writer, "notion-inbox", fetch_notion_inbox(env, writer), env),
    ]
    return 0 if all(results) else 1


def main() -> None:
    from .writer import Writer  # here, so tests of run_all don't need a database driver

    env = dict(os.environ)
    if not env.get("HUB_DB_URL"):
        sys.exit("HUB_DB_URL is not set")
    try:
        writer = Writer(env["HUB_DB_URL"])
    except Exception as exc:  # noqa: BLE001 - no database means no runs can be recorded
        sys.exit(f"could not connect to the Hub database ({type(exc).__name__})")
    try:
        sys.exit(run_all(writer, env))
    finally:
        writer.close()
