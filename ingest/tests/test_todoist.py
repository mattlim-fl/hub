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


def test_task_in_both_lists_is_completed_once():
    items = items_by_id()
    assert len(items) == 4
    assert items["t1"].status == "completed"


def test_unknown_project_and_no_due():
    t = items_by_id()["t3"]
    assert t.project is None and t.due is None
