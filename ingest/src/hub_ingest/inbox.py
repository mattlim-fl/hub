"""Agent outputs: new files in the records repo's inbox/, for the outputs table.

The format is in inbox/README.md in the records repo. A file that doesn't meet it is
skipped and named, never repaired or guessed at.
"""

from datetime import datetime
from pathlib import Path

import yaml

from .ctl_records import split_frontmatter
from .models import Output

REQUIRED_TEXT = ("kind", "title", "produced_by")


# --- pure parsing ---------------------------------------------------------


def _produced_at(value) -> datetime:
    # Unquoted, YAML reads an ISO time as a datetime; quoted, it stays a string.
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        raise TypeError("produced_at is not a date and time")
    if value.tzinfo is None:
        raise ValueError("produced_at has no time zone")
    return value


def parse_output(rel_path: str, text: str) -> Output:
    """rel_path is inbox/..., relative to the records repo; it becomes the id."""
    header, body = split_frontmatter(text)
    for field in REQUIRED_TEXT:
        value = header.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} missing or not text")
    if "produced_at" not in header:
        raise ValueError("produced_at missing")
    tags = header.get("tags") or []
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        raise ValueError("tags is not a list of words")
    if not body.strip():
        raise ValueError("empty body")
    # Postgres text can't hold NUL. Refused here, it's one skipped file; left to the
    # database, it would fail the whole insert and block every later file.
    if "\x00" in text:
        raise ValueError("contains a NUL character")
    return Output(
        id=rel_path,
        kind=header["kind"].strip(),
        title=header["title"].strip(),
        body=body.strip("\n"),
        produced_by=header["produced_by"].strip(),
        produced_at=_produced_at(header["produced_at"]),
        tags=tags,
    )


# --- filesystem edge ------------------------------------------------------


def collect(root: Path, known: set[str]) -> tuple[list[Output], list[str]]:
    """Parse inbox files under root/inbox not in known (ids already stored).
    Returns (outputs, skipped), where skipped names each refused file and why."""
    inbox = root / "inbox"
    if not inbox.is_dir():
        raise FileNotFoundError(f"no inbox/ folder in {root}")
    outputs: list[Output] = []
    skipped: list[str] = []
    for path in sorted(inbox.rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        if rel == "inbox/README.md" or rel in known or not path.is_file():
            continue
        try:
            outputs.append(parse_output(rel, path.read_text(encoding="utf-8")))
        except (ValueError, TypeError, OSError, yaml.YAMLError) as exc:
            skipped.append(f"{rel}: {exc}")
    return outputs, skipped
