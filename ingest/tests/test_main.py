from hub_ingest.main import run_all, run_source, scrub
from hub_ingest.models import Item


class FakeWriter:
    def __init__(self):
        self.runs = {}
        self.next_id = 1

    def start_run(self, source):
        run_id = self.next_id
        self.next_id += 1
        self.runs[run_id] = {"source": source, "status": "running"}
        return run_id

    def finish_ok(self, run_id, items, note):
        self.runs[run_id].update(status="ok", items=len(items), note=note)

    def finish_failed(self, run_id, note):
        self.runs[run_id].update(status="failed", note=note)


ITEM = Item(source="ctl", external_id="a/b", kind="change", title="t")


def test_ok_run():
    w = FakeWriter()
    assert run_source(w, "ctl", lambda: ([ITEM], None), {}) is True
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
    # No TODOIST_TOKEN, so todoist fails; ctl reads an empty but valid checkout.
    (tmp_path / "projects").mkdir()
    w = FakeWriter()
    assert run_all(w, {"CTL_RECORDS_DIR": str(tmp_path)}) == 1
    assert [(r["source"], r["status"]) for r in w.runs.values()] == [
        ("todoist", "failed"),
        ("ctl", "ok"),
    ]


def test_missing_ctl_checkout_fails_only_ctl(tmp_path, monkeypatch):
    monkeypatch.setattr("hub_ingest.todoist.fetch", lambda token: [ITEM])
    w = FakeWriter()
    code = run_all(w, {"TODOIST_TOKEN": "x", "CTL_RECORDS_DIR": str(tmp_path / "missing")})
    assert code == 1
    assert [r["status"] for r in w.runs.values()] == ["ok", "failed"]


def test_scrub_caps_length():
    assert len(scrub("x" * 5000, {})) == 1000


def test_unreadable_ctl_record_fails_the_ctl_run(monkeypatch):
    from pathlib import Path

    monkeypatch.setattr("hub_ingest.todoist.fetch", lambda token: [ITEM])
    fixtures = Path(__file__).parent / "fixtures" / "ctl-records"  # has one broken change.md
    w = FakeWriter()
    assert run_all(w, {"TODOIST_TOKEN": "x", "CTL_RECORDS_DIR": str(fixtures)}) == 1
    ctl = w.runs[2]
    assert ctl["status"] == "failed" and "2026-11-21-broken" in ctl["note"]


def test_scrub_db_password_alone():
    env = {"HUB_DB_URL": "postgresql://hub_ingest.ref:pw123456@host:5432/postgres"}
    assert "pw123456" not in scrub("auth failed: password pw123456 rejected", env)
