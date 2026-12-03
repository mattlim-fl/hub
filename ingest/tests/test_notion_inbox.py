import copy
import io
import json
import urllib.error
from datetime import UTC, datetime
from pathlib import Path

import pytest

from hub_ingest import notion_inbox
from hub_ingest.notion_inbox import body_of, parse_row

FIX = Path(__file__).parent / "fixtures" / "notion"
PAGE = json.loads((FIX / "page.json").read_text())
BLOCKS = json.loads((FIX / "blocks.json").read_text())["results"]


def test_parses_a_row():
    out = parse_row(PAGE, BLOCKS)
    assert out.id == "notion/42bc7345-9c41-813e-9930-cebab0c1b750"
    assert (out.kind, out.title, out.produced_by) == ("brief", "Brief, Thu 3 Dec", "daily-brief")
    assert out.produced_at == datetime(2026, 12, 3, 9, 12, tzinfo=UTC)
    assert out.body == "**One thing:** NextGen docs review.\n\n- Needs you: chase Ollie"
    assert out.tags == ["morning"]


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda p: p["properties"]["Kind"].update(select=None), "Kind missing"),
        (lambda p: p["properties"]["Title"].update(title=[]), "Title missing"),
        (lambda p: p["properties"]["Produced by"].update(rich_text=[]), "Produced by missing"),
    ],
)
def test_refuses_a_row_missing_a_field(change, message):
    page = copy.deepcopy(PAGE)
    change(page)
    with pytest.raises(ValueError, match=message):
        parse_row(page, BLOCKS)


def test_time_is_notions_not_the_writers():
    # The writer typed 12:33 on a page Notion created at 09:12: Notion's stamp wins.
    page = copy.deepcopy(PAGE)
    page["properties"]["Produced at"]["date"]["start"] = "2026-12-03T12:33:00.000+00:00"
    assert parse_row(page, BLOCKS).produced_at == datetime(2026, 12, 3, 9, 12, tzinfo=UTC)


def test_body_must_be_exactly_one_code_block():
    para = {"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "x"}]}}
    with pytest.raises(ValueError, match="found 0"):
        body_of([para])
    with pytest.raises(ValueError, match="found 2"):
        body_of(BLOCKS + BLOCKS)
    empty = {"type": "code", "code": {"rich_text": [{"plain_text": "\n"}]}}
    with pytest.raises(ValueError, match="empty body"):
        body_of([empty])


def test_refuses_nul():
    blocks = copy.deepcopy(BLOCKS)
    blocks[0]["code"]["rich_text"][0]["plain_text"] = "bad\x00"
    with pytest.raises(ValueError, match="NUL"):
        parse_row(PAGE, blocks)


def _fake_api(pages):
    def call(token, path, payload=None):
        if path.startswith("databases/"):
            return {"results": pages, "has_more": False}
        page_id = path.split("/")[1]
        if page_id == "bad":
            return {"results": []}
        return {"results": BLOCKS}

    return call


def test_fetch_takes_only_new_rows_and_names_bad_ones(monkeypatch):
    stored = copy.deepcopy(PAGE) | {"id": "stored"}
    bad = copy.deepcopy(PAGE) | {"id": "bad"}
    trashed = copy.deepcopy(PAGE) | {"id": "gone", "in_trash": True}
    monkeypatch.setattr(notion_inbox, "_call", _fake_api([PAGE, stored, bad, trashed]))
    outputs, skipped = notion_inbox.fetch("tok", "db", {"notion/stored"})
    assert [o.id for o in outputs] == [f"notion/{PAGE['id']}"]
    assert skipped == ["notion/bad: expected one code block, found 0"]


def test_http_error_names_the_status_only(monkeypatch):
    def fail(token, path, payload=None):
        raise urllib.error.HTTPError(
            "https://api.notion.com/v1/x", 401, "secret-tok", {}, io.BytesIO()
        )

    monkeypatch.setattr(notion_inbox, "_call", fail)
    with pytest.raises(RuntimeError) as err:
        notion_inbox.fetch("secret-tok", "db", set())
    assert str(err.value) == "Notion request failed: HTTP 401"
    assert err.value.__cause__ is None and err.value.__suppress_context__
