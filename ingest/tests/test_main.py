from pathlib import Path

from hub_ingest.main import Fetched, fetch_calendar, fetch_inbox, run_all, run_source, scrub
from hub_ingest.models import Item

INBOX_ROOT = Path(__file__).parent / "fixtures" / "records-inbox"


class FakeWriter:
    def __init__(self, stored=()):
        self.runs = {}
        self.next_id = 1
        self.stored = set(stored)

    def start_run(self, source):
        run_id = self.next_id
        self.next_id += 1
        self.runs[run_id] = {"source": source, "status": "running"}
        return run_id

    def output_ids(self):
        return set(self.stored)

    def finish_ok(self, run_id, items, note, outputs=()):
        self.runs[run_id].update(status="ok", items=len(items), note=note)
        if outputs:
            self.runs[run_id]["outputs"] = [o.id for o in outputs]

    def finish_failed(self, run_id, note):
        self.runs[run_id].update(status="failed", note=note)


ITEM = Item(source="ctl", external_id="a/b", kind="change", title="t")


def by_source(w):
    return {r["source"]: r for r in w.runs.values()}


def test_ok_run():
    w = FakeWriter()
    assert run_source(w, "ctl", lambda: Fetched([ITEM]), {}) is True
    assert w.runs[1] == {"source": "ctl", "status": "ok", "items": 1, "note": None}


def test_failure_is_recorded_with_secret_scrubbed():
    w = FakeWriter()

    def boom():
        raise RuntimeError("401 for token sekret123")

    assert run_source(w, "todoist", boom, {"TODOIST_TOKEN": "sekret123"}) is False
    assert w.runs[1]["status"] == "failed"
    assert "sekret123" not in w.runs[1]["note"]
    assert "<TODOIST_TOKEN>" in w.runs[1]["note"]


def test_one_source_failing_does_not_stop_the_other(tmp_path):
    # No TODOIST_TOKEN or GCAL_ICS_URL, so those fail; the records checkout is empty but valid.
    (tmp_path / "projects").mkdir()
    (tmp_path / "inbox").mkdir()
    w = FakeWriter()
    assert run_all(w, {"CTL_RECORDS_DIR": str(tmp_path)}) == 1
    assert {s: r["status"] for s, r in by_source(w).items()} == {
        "todoist": "failed",
        "calendar": "failed",
        "ctl": "ok",
        "inbox": "ok",
        "notion-inbox": "failed",
    }


def test_missing_ctl_checkout_fails_only_ctl(tmp_path, monkeypatch):
    monkeypatch.setattr("hub_ingest.todoist.fetch", lambda token: [ITEM])
    monkeypatch.setattr("hub_ingest.calendar.fetch", lambda url: [])
    w = FakeWriter()
    env = {"TODOIST_TOKEN": "x", "GCAL_ICS_URL": "u", "CTL_RECORDS_DIR": str(tmp_path / "missing")}
    assert run_all(w, env) == 1
    assert {s: r["status"] for s, r in by_source(w).items()} == {
        "todoist": "ok",
        "calendar": "ok",
        "ctl": "failed",
        "inbox": "failed",  # same checkout, so the same cause
        "notion-inbox": "failed",  # no NOTION_TOKEN
    }


def test_scrub_caps_length():
    assert len(scrub("x" * 5000, {})) == 1000


def test_unreadable_ctl_record_fails_the_ctl_run(monkeypatch):
    from pathlib import Path

    monkeypatch.setattr("hub_ingest.todoist.fetch", lambda token: [ITEM])
    fixtures = Path(__file__).parent / "fixtures" / "ctl-records"  # has one broken change.md
    w = FakeWriter()
    assert run_all(w, {"TODOIST_TOKEN": "x", "CTL_RECORDS_DIR": str(fixtures)}) == 1
    ctl = by_source(w)["ctl"]
    assert ctl["status"] == "failed" and "2026-11-21-broken" in ctl["note"]


def test_scrub_db_password_alone():
    env = {"HUB_DB_URL": "postgresql://hub_ingest.ref:pw123456@host:5432/postgres"}
    assert "pw123456" not in scrub("auth failed: password pw123456 rejected", env)


def test_calendar_address_is_scrubbed_from_a_failed_run(monkeypatch):
    url = "https://calendar.google.com/calendar/ical/me/private-abc123/basic.ics"

    def boom(u):
        raise ValueError(f"unknown url type: {u!r}")

    monkeypatch.setattr("hub_ingest.calendar.fetch", boom)
    w = FakeWriter()
    env = {"GCAL_ICS_URL": url}
    run_source(w, "calendar", fetch_calendar(env), env)
    assert "private-abc123" not in w.runs[1]["note"]
    assert "<GCAL_ICS_URL>" in w.runs[1]["note"]


def test_inbox_run_stays_ok_with_skips_named_and_inserts_only_new():
    stored = {"inbox/2026/11/2026-11-30T0648-daily-brief.md"}
    w = FakeWriter(stored)
    env = {"CTL_RECORDS_DIR": str(INBOX_ROOT)}
    assert run_source(w, "inbox", fetch_inbox(env, w), env) is True
    run = w.runs[1]
    assert run["status"] == "ok"
    assert run["outputs"] == [
        "inbox/2026/12/2026-12-03T0648-daily-brief.md",
        "inbox/2026/12/2026-12-03T1200-research.md",
    ]
    assert run["note"].startswith("4 skipped: ") and "0700-naive.md" in run["note"]
