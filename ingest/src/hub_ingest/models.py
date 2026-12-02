from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class Item:
    """One row of the items table, as a parser produces it (last_seen_run is set by the writer)."""

    source: str
    external_id: str
    kind: str
    title: str
    status: str | None = None
    due: date | None = None
    project: str | None = None
    url: str | None = None
    extra: dict = field(default_factory=dict)
    source_updated_at: datetime | None = None
    starts_at: datetime | None = None  # events only
    ends_at: datetime | None = None


def dedupe(items: list[Item]) -> list[Item]:
    """Keep the last item per (source, external_id), preserving first-seen order."""
    by_key: dict[tuple[str, str], Item] = {}
    for item in items:
        by_key[(item.source, item.external_id)] = item
    return list(by_key.values())


@dataclass(frozen=True)
class Output:
    """One row of the outputs table: an agent's output, from a file in the records inbox."""

    id: str  # the file's path in the records repo, inbox/...
    kind: str
    title: str
    body: str
    produced_by: str
    produced_at: datetime
    tags: list[str] = field(default_factory=list)
