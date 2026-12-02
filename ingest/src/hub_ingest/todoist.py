"""Todoist: open tasks plus tasks completed in the last 7 days. Read endpoints only."""

import json
import urllib.parse
import urllib.request
from datetime import UTC, date, datetime, timedelta

from .models import Item, dedupe

API = "https://api.todoist.com/api/v1/"
TASK_URL = "https://app.todoist.com/app/task/{id}"
COMPLETED_WINDOW = timedelta(days=7)


# --- pure parsing ---------------------------------------------------------


def _parse_due(due: dict | None) -> date | None:
    if not due or not due.get("date"):
        return None
    # A due date is "2026-12-03", or a datetime "2026-12-03T10:00:00[Z]" for timed tasks.
    return date.fromisoformat(due["date"][:10])


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def parse_task(task: dict, project_names: dict[str, str]) -> Item:
    completed = bool(task.get("checked") or task.get("completed_at"))
    return Item(
        source="todoist",
        external_id=str(task["id"]),
        kind="task",
        title=task.get("content") or "(untitled)",
        status="completed" if completed else "open",
        due=_parse_due(task.get("due")),
        project=project_names.get(str(task.get("project_id"))),
        url=TASK_URL.format(id=task["id"]),
        extra={
            "priority": task.get("priority"),
            "labels": task.get("labels") or [],
            "completed_at": task.get("completed_at"),
        },
        source_updated_at=_parse_ts(
            task.get("updated_at") or task.get("completed_at") or task.get("added_at")
        ),
    )


def parse_tasks(open_tasks: list[dict], completed: list[dict], projects: list[dict]) -> list[Item]:
    """Only a recurring task can be in both lists: completed once, open again with the
    next due date. The open copy is the one that matters, so it goes last and wins."""
    names = {str(p["id"]): p["name"] for p in projects}
    return dedupe([parse_task(t, names) for t in [*completed, *open_tasks]])


# --- network edge ---------------------------------------------------------


def _get_all(token: str, path: str, list_key: str, params: dict | None = None) -> list[dict]:
    """GET a paginated v1 endpoint, following next_cursor until it runs out."""
    results: list[dict] = []
    params = {**(params or {}), "limit": 200}
    while True:
        url = API + path + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.load(resp)
        results.extend(body[list_key])
        cursor = body.get("next_cursor")
        if not cursor:
            return results
        params["cursor"] = cursor


def fetch(token: str, now: datetime | None = None) -> list[Item]:
    now = now or datetime.now(UTC)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    window = {"since": (now - COMPLETED_WINDOW).strftime(fmt), "until": now.strftime(fmt)}
    projects = _get_all(token, "projects", "results")
    open_tasks = _get_all(token, "tasks", "results")
    completed = _get_all(token, "tasks/completed/by_completion_date", "items", window)
    return parse_tasks(open_tasks, completed, projects)
