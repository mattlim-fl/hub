import json
from datetime import UTC, date, datetime
from pathlib import Path

from hub_ingest.todoist import parse_tasks

F = Path(__file__).parent / "fixtures" / "todoist"


def load(name, key):
    return json.loads((F / name).read_text())[key]


def items_by_id():
    items = parse_tasks(
        load("tasks.json", "results"),
        load("completed.json", "items"),
        load("projects.json", "results"),
    )
    return {i.external_id: i for i in items}


def test_open_task_fields():
    t = items_by_id()["t2"]
    assert (t.source, t.kind, t.title, t.status) == ("todoist", "task", "Call bank", "open")
    assert t.project == "Inbox"
    assert t.due == date(2026, 12, 4)  # timed due date keeps only the day
    assert t.extra == {"priority": 1, "labels": [], "completed_at": None}
    assert t.url == "https://app.todoist.com/app/task/t2"
    assert t.source_updated_at == datetime(2026, 12, 1, 8, 0, tzinfo=UTC)  # falls back to added_at


def test_completed_task():
    t = items_by_id()["t4"]
    assert t.status == "completed"
    assert t.extra["labels"] == ["admin"] and t.extra["priority"] == 4
    assert t.due is None


def test_recurring_task_in_both_lists_stays_open_with_next_due():
    items = items_by_id()
    assert len(items) == 4
    assert items["t1"].status == "open"
    assert items["t1"].due == date(2026, 12, 10)


def test_unknown_project_and_no_due():
    t = items_by_id()["t3"]
    assert t.project is None and t.due is None


def test_fetch_follows_cursors_and_sends_bearer(monkeypatch):
    import io
    import urllib.parse

    from hub_ingest import todoist

    pages = {
        ("projects", None): {"results": [{"id": "p1", "name": "Inbox"}], "next_cursor": None},
        ("tasks", None): {"results": [{"id": "a", "content": "A"}], "next_cursor": "c2"},
        ("tasks", "c2"): {"results": [{"id": "b", "content": "B"}], "next_cursor": None},
        ("tasks/completed/by_completion_date", None): {"items": [], "next_cursor": None},
    }
    seen = []

    def fake_urlopen(req, timeout):
        url = urllib.parse.urlparse(req.full_url)
        query = urllib.parse.parse_qs(url.query)
        path = url.path.removeprefix("/api/v1/")
        seen.append((req.get_method(), path, req.get_header("Authorization"), query))
        return io.BytesIO(json.dumps(pages[(path, query.get("cursor", [None])[0])]).encode())

    monkeypatch.setattr(todoist.urllib.request, "urlopen", fake_urlopen)
    items = todoist.fetch("tok", now=datetime(2026, 12, 2, 5, 20, tzinfo=UTC))
    assert [i.external_id for i in items] == ["a", "b"]
    assert all(m == "GET" and auth == "Bearer tok" for m, _, auth, _ in seen)
    completed_query = next(q for _, p, _, q in seen if p.startswith("tasks/completed"))
    assert completed_query["since"] == ["2026-11-25T05:20:00Z"]
    assert completed_query["until"] == ["2026-12-02T05:20:00Z"]
