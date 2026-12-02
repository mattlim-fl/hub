from datetime import UTC, datetime
from pathlib import Path

import pytest

from hub_ingest.ctl_records import _as_time, collect, pull_note_sort_key, split_frontmatter

ROOT = Path(__file__).parent / "fixtures" / "ctl-records"


@pytest.fixture(scope="module")
def collected():
    items, skipped = collect(ROOT)
    return {i.external_id: i for i in items}, skipped


def test_change_fields(collected):
    items, _ = collected
    c = items["alpha/2026-11-26-thing"]
    assert (c.source, c.kind, c.title, c.status, c.project) == (
        "ctl",
        "change",
        "Add the thing",
        "waiting",
        "alpha",
    )
    assert c.extra["template"] == "feature"
    assert c.extra["stage"] == "measure"
    assert c.extra["needs_you"] == "Impact check due"
    assert c.extra["prs"] == ["https://github.com/example/alpha/pull/3"]
    assert c.source_updated_at == datetime(2026, 11, 28, tzinfo=UTC)
    assert c.url.endswith("projects/alpha/changes/2026-11-26-thing/change.md")


def test_schema1_change_uses_category(collected):
    items, _ = collected
    assert items["alpha/2026-11-20-old"].extra["template"] == "bug"


def test_broken_change_is_skipped_not_fatal(collected):
    items, skipped = collected
    assert "alpha/2026-11-21-broken" not in items
    assert len(skipped) == 1 and "2026-11-21-broken" in skipped[0]


def test_only_newest_pull_note(collected):
    items, _ = collected
    notes = [i for i in items.values() if i.kind == "pull_note"]
    assert [n.external_id for n in notes] == ["alpha/pulls/2026-12-02-0501"]
    n = notes[0]
    assert n.status == "partial"
    assert n.extra["needs_you"] == ["2026-11-26-thing: its impact check is due."]
    assert n.extra["not_read"] == ["Notion: notes (needs a connector)"]
    assert n.source_updated_at == datetime(2026, 12, 2, 5, 1, tzinfo=UTC)


def test_project_without_records_yields_nothing(collected):
    items, _ = collected
    assert not any(i.project == "beta" for i in items.values())


def test_missing_checkout_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        collect(tmp_path)


def test_frontmatter_errors():
    with pytest.raises(ValueError):
        split_frontmatter("no header")
    with pytest.raises(ValueError):
        split_frontmatter("---\na: 1\n")


def test_pull_note_names():
    assert pull_note_sort_key("2026-12-02-0501.md") == ("2026-12-02", "0501")
    assert pull_note_sort_key("2026-12-02.md") == ("2026-12-02", "0000")
    assert pull_note_sort_key("README.md") is None


def test_unquoted_time_read_as_base60():
    assert _as_time(301).isoformat() == "05:01:00"
    assert _as_time("14:43").isoformat() == "14:43:00"
