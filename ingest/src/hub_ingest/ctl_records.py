"""ctl records: every change.md, and the newest pull note per project, from a checkout of ctl-records."""

from datetime import UTC, date, datetime, time
from pathlib import Path

import yaml

from .models import Item

REPO_URL = "https://github.com/mattlim-fl/ctl-records/blob/main/"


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


def parse_pull_note(rel_path: str, text: str) -> Item:
    """rel_path is projects/<project>/pulls/YYYY-MM-DD-HHMM.md."""
    header, body = split_frontmatter(text)
    parts = rel_path.split("/")
    project = header.get("project") or parts[1]
    stem = Path(rel_path).stem
    note_date = _as_date(header.get("date"))
    note_time = str(header.get("time") or "00:00")
    when = None
    if note_date:
        when = datetime.combine(note_date, time.fromisoformat(note_time), UTC)
    needs_you = [b for b in _section_bullets(body, "Needs you") if b != "Nothing new."]
    return Item(
        source="ctl",
        external_id=f"{project}/pulls/{stem}",
        kind="pull_note",
        title=f"Pull note {project} {note_date or stem} {note_time}",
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
        notes = sorted(project.glob("pulls/*.md"))  # YYYY-MM-DD-HHMM names sort by time
        if notes:
            _try(parse_pull_note, notes[-1])
    return items, skipped
