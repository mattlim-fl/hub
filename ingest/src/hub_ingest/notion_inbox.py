"""Agent outputs from the Hub inbox database in Notion, for the outputs table.

Claude jobs that can't push to GitHub (the Cowork daily brief) write here instead of
the records inbox/. One row per output: Title, Kind, Produced by, Tags, and the body as
the page's single markdown code block. produced_at is the page's creation time, stamped
by Notion: a model filling in the time itself can guess it (seen 3 Dec: 12:33 on a page
created 12:31), and the Hub picks the newest brief by it. A row that
doesn't meet that is skipped and named, never repaired or guessed at. Rows are never
re-read once stored: like inbox files, an output doesn't change after it's written.
"""

import json
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta

from .models import Output

API = "https://api.notion.com/v1/"
VERSION = "2022-06-28"
WINDOW = timedelta(days=30)  # rows older than this were stored on an earlier run


# --- pure parsing ---------------------------------------------------------


def _text(prop: dict | None) -> str:
    """Plain text of a title or rich_text property."""
    if not prop:
        return ""
    return "".join(part.get("plain_text", "") for part in prop.get(prop.get("type"), []) or [])


def _created(page: dict) -> datetime:
    value = datetime.fromisoformat(page["created_time"])  # Python 3.11+ reads the Z
    if value.tzinfo is None:
        raise ValueError("created_time has no time zone")
    return value


def body_of(blocks: list[dict]) -> str:
    """The page's single markdown code block, as text."""
    code = [b for b in blocks if b.get("type") == "code"]
    if len(code) != 1:
        raise ValueError(f"expected one code block, found {len(code)}")
    text = "".join(part.get("plain_text", "") for part in code[0]["code"].get("rich_text", []))
    if not text.strip():
        raise ValueError("empty body")
    return text.strip("\n")


def parse_row(page: dict, blocks: list[dict]) -> Output:
    props = page.get("properties", {})
    title = _text(props.get("Title")).strip()
    produced_by = _text(props.get("Produced by")).strip()
    kind = ((props.get("Kind") or {}).get("select") or {}).get("name", "")
    for name, value in (("Title", title), ("Kind", kind), ("Produced by", produced_by)):
        if not value:
            raise ValueError(f"{name} missing")
    body = body_of(blocks)
    # Postgres text can't hold NUL: refused here it's one skipped row, not a failed insert.
    if "\x00" in body + title + produced_by:
        raise ValueError("contains a NUL character")
    tags = [t["name"] for t in (props.get("Tags") or {}).get("multi_select", [])]
    return Output(
        id=f"notion/{page['id']}",
        kind=kind,
        title=title,
        body=body,
        produced_by=produced_by,
        produced_at=_created(page),
        tags=tags,
    )


# --- network edge ---------------------------------------------------------


def _call(token: str, path: str, payload: dict | None = None) -> dict:
    req = urllib.request.Request(
        API + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": VERSION,
            "Content-Type": "application/json",
        },
        method="POST" if payload is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def _rows(token: str, database_id: str, since: datetime) -> list[dict]:
    query = {
        "filter": {"timestamp": "created_time", "created_time": {"on_or_after": since.isoformat()}},
        "page_size": 100,
    }
    rows: list[dict] = []
    while True:
        body = _call(token, f"databases/{database_id}/query", query)
        rows.extend(body["results"])
        if not body.get("has_more"):
            return rows
        query["start_cursor"] = body["next_cursor"]


def _blocks(token: str, page_id: str) -> list[dict]:
    # An output is a handful of blocks: the first 100 are read. A code block past them
    # would count as missing, so the row is skipped and named, not half-read.
    return _call(token, f"blocks/{page_id}/children?page_size=100")["results"]


def fetch(token: str, database_id: str, known: set[str], now: datetime | None = None):
    """New rows as outputs. Returns (outputs, skipped). Network errors raise, without
    the token or the library's message (which can quote the request)."""
    now = now or datetime.now(UTC)
    outputs: list[Output] = []
    skipped: list[str] = []
    try:
        rows = _rows(token, database_id, now - WINDOW)
        for page in rows:
            if f"notion/{page['id']}" in known or page.get("archived") or page.get("in_trash"):
                continue
            try:
                outputs.append(parse_row(page, _blocks(token, page["id"])))
            except (ValueError, KeyError, TypeError) as exc:
                skipped.append(f"notion/{page['id']}: {exc}")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Notion request failed: HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Notion request failed ({type(exc).__name__})") from None
    return outputs, skipped
