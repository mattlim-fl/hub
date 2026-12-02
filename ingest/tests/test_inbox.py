from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from hub_ingest.inbox import collect, parse_output

ROOT = Path(__file__).parent / "fixtures" / "records-inbox"
STORED = {"inbox/2026/11/2026-11-30T0648-daily-brief.md"}


def run():
    outputs, skipped = collect(ROOT, STORED)
    return {o.id: o for o in outputs}, skipped


def test_good_brief():
    outputs, _ = run()
    b = outputs["inbox/2026/12/2026-12-03T0648-daily-brief.md"]
    assert (b.kind, b.title, b.produced_by) == ("brief", "Brief, Thu 3 Dec", "daily-brief")
    assert b.produced_at == datetime(2026, 12, 3, 6, 48, tzinfo=UTC)
    assert b.tags == []
    # A --- rule inside the body stays in the body.
    assert b.body.startswith("## Today") and "That rule above is body" in b.body


def test_quoted_time_with_offset_and_tags():
    outputs, _ = run()
    n = outputs["inbox/2026/12/2026-12-03T1200-research.md"]
    assert n.produced_at == datetime(2026, 12, 3, 12, tzinfo=timezone(timedelta(hours=1)))
    assert n.tags == ["housing", "au"] and n.kind == "note"


def test_bad_files_are_skipped_and_named_never_guessed():
    outputs, skipped = run()
    assert sorted(outputs) == [
        "inbox/2026/12/2026-12-03T0648-daily-brief.md",
        "inbox/2026/12/2026-12-03T1200-research.md",
    ]
    reasons = dict(s.split(": ", 1) for s in skipped)
    assert reasons["inbox/2026/12/2026-12-03T0700-naive.md"] == "produced_at has no time zone"
    assert reasons["inbox/2026/12/2026-12-03T0701-no-title.md"] == "title missing or not text"
    assert reasons["inbox/2026/12/2026-12-03T0703-empty.md"] == "empty body"
    assert "inbox/2026/12/2026-12-03T0702-bad-yaml.md" in reasons
    assert len(skipped) == 4


def test_readme_and_stored_files_are_not_read():
    outputs, skipped = run()
    assert "inbox/README.md" not in outputs and not any("README" in s for s in skipped)
    assert not STORED & set(outputs)


def test_tags_must_be_words():
    text = "---\nkind: note\ntitle: t\nproduced_by: x\nproduced_at: 2026-12-03T06:48:00Z\n"
    with pytest.raises(ValueError, match="tags"):
        parse_output("inbox/x.md", text + "tags: housing\n---\nbody\n")


def test_missing_inbox_folder_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        collect(tmp_path, set())


def test_nul_character_is_refused_not_left_to_the_database():
    text = "---\nkind: note\ntitle: t\nproduced_by: x\nproduced_at: 2026-12-03T06:48:00Z\n---\na\x00b\n"
    with pytest.raises(ValueError, match="NUL"):
        parse_output("inbox/x.md", text)
