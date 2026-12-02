"""ctl records: every change.md, and the newest pull note per project, from a checkout of ctl-records."""

import re
from datetime import UTC, date, datetime, time
from pathlib import Path

import yaml

from .models import Item

REPO_URL = "https://github.com/mattlim-fl/ctl-records/blob/main/"
# Pull notes are YYYY-MM-DD-HHMM.md; some older ones are YYYY-MM-DD.md.
PULL_NOTE_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:-(\d{4}))?\.md$")


# --- pure parsing ---------------------------------------------------------


def split_frontmatter(text: str) -> tuple[dict, str]:
    """Return (header, body) for a markdown file with a leading YAML header between --- lines."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("no frontmatter")
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            header = yaml.safe_load("\n".join(lines[1:i])) or {}
            if not isinstance(header, dict):
                raise ValueError("frontmatter is not a mapping")
            return header, "\n".join(lines[i + 1 :])
    raise ValueError("unclosed frontmatter")


def _jsonable(value):
    """YAML turns 2026-12-02 into a date; jsonb needs strings."""
    if isinstance(value, date | datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    return value


def _as_date(value) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str) and value:
        return date.fromisoformat(value)
    return None


def _section_bullets(body: str, heading: str) -> list[str]:
    """Bullet lines under '## <heading>', up to the next heading."""
    out, inside = [], False
    for line in body.splitlines():
        if line.startswith("## "):
            inside = line[3:].strip().lower() == heading.lower()
            continue
        if inside and line.lstrip().startswith("- "):
            out.append(line.lstrip()[2:].strip())
    return out


def parse_change(rel_path: str, text: str) -> Item:
    """rel_path is projects/<project>/changes/<id>/change.md."""
    header, _ = split_frontmatter(text)
    parts = rel_path.split("/")
    project = header.get("project") or parts[1]
    change_id = header.get("id") or parts[3]
    updated = _as_date(header.get("updated"))
    return Item(
        source="ctl",
        external_id=f"{project}/{change_id}",
        kind="change",
        title=str(header.get("title") or change_id),
        status=header.get("status"),
        project=project,
        url=REPO_URL + rel_path,
        extra=_jsonable(
            {
                # Schema 1 records have category instead of template.
                "template": header.get("template") or header.get("category"),
                "stage": header.get("stage"),
                "needs_you": header.get("needs_you") or "",
                "parent": header.get("parent") or "",
                "prs": header.get("prs") or [],
                "schema": header.get("schema"),
            }
        ),
        source_updated_at=datetime.combine(updated, time(), UTC) if updated else None,
    )


def _as_time(value) -> time:
    """The note's time. Unquoted, YAML 1.1 reads 05:01 as the base-60 number 301."""
    if isinstance(value, int):
        return time(value // 60, value % 60)
    return time.fromisoformat(str(value or "00:00"))


def pull_note_sort_key(name: str) -> tuple[str, str] | None:
    """(date, HHMM) for a pull note file name, or None if it isn't one."""
    m = PULL_NOTE_NAME.match(name)
    return (m.group(1), m.group(2) or "0000") if m else None


def parse_pull_note(rel_path: str, text: str) -> Item:
    """rel_path is projects/<project>/pulls/YYYY-MM-DD-HHMM.md."""
    header, body = split_frontmatter(text)
    parts = rel_path.split("/")
    project = header.get("project") or parts[1]
    stem = Path(rel_path).stem
    note_date = _as_date(header.get("date"))
    note_time = _as_time(header.get("time"))
    when = datetime.combine(note_date, note_time, UTC) if note_date else None
    needs_you = [b for b in _section_bullets(body, "Needs you") if b != "Nothing new."]
    return Item(
        source="ctl",
        external_id=f"{project}/pulls/{stem}",
        kind="pull_note",
        title=f"Pull note {project} {note_date or stem} {note_time:%H:%M}",
        status=header.get("status"),
        project=project,
        url=REPO_URL + rel_path,
        extra=_jsonable(
            {
                "folded": header.get("folded") or "",
                "sources": header.get("sources") or [],
                "not_read": header.get("not_read") or [],
                "last_commit": header.get("last_commit") or "",
                "needs_you": needs_you,
            }
        ),
        source_updated_at=when,
    )


# --- filesystem edge ------------------------------------------------------


def collect(root: Path) -> tuple[list[Item], list[str]]:
    """Parse a ctl-records checkout. Returns (items, skipped), where skipped
    lists files that couldn't be parsed and why. A bad file doesn't stop the rest."""
    projects_dir = root / "projects"
    if not projects_dir.is_dir():
        raise FileNotFoundError(f"no projects/ folder in {root}")
    items: list[Item] = []
    skipped: list[str] = []

    def _try(parser, path: Path):
        rel = path.relative_to(root).as_posix()
        try:
            items.append(parser(rel, path.read_text(encoding="utf-8")))
        # One malformed record must not sink the source.
        except (ValueError, TypeError, OSError, yaml.YAMLError) as exc:
            skipped.append(f"{rel}: {exc}")

    for project in sorted(p for p in projects_dir.iterdir() if p.is_dir()):
        for change in sorted(project.glob("changes/*/change.md")):
            _try(parse_change, change)
        notes = [p for p in project.glob("pulls/*.md") if pull_note_sort_key(p.name)]
        if notes:
            _try(parse_pull_note, max(notes, key=lambda p: pull_note_sort_key(p.name)))
    return items, skipped
