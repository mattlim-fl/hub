from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from hub_ingest import calendar
from hub_ingest.calendar import parse_ics

ICS = (Path(__file__).parent / "fixtures" / "calendar" / "basic.ics").read_bytes()
NOW = datetime(2026, 12, 2, 16, 0, tzinfo=UTC)  # a Wednesday afternoon


def by_title():
    return {i.title: i for i in parse_ics(ICS, NOW)}


def test_window_is_today_plus_14_days_in_order():
    items = parse_ics(ICS, NOW)
    assert [i.title for i in items] == [
        "Earlier today",  # today, already over: still today's
        "Dentist",
        "Weekend away",
        "Club run (late)",
        "Bin day",
        "Club run",  # Tue 15 Dec; 17 Dec is past the window, 1 Dec before it
    ]
    assert all((i.source, i.kind) == ("calendar", "event") for i in items)


def test_timed_event_fields():
    e = by_title()["Dentist"]
    assert e.starts_at == datetime(2026, 12, 3, 9, 0, tzinfo=UTC)  # GMT in December
    assert e.ends_at == datetime(2026, 12, 3, 9, 30, tzinfo=UTC)
    assert e.due == date(2026, 12, 3)
    assert e.status == "confirmed"
    assert e.extra == {"all_day": False, "location": "High St", "recurring": False}
    assert e.external_id == "dentist@google.com/20261203T090000Z"
    assert e.url == "https://calendar.google.com/calendar/r/day/2026/12/3"
    assert e.source_updated_at == datetime(2026, 12, 1, 10, 0, tzinfo=UTC)


def test_recurring_expanded_with_exdate_cancel_and_move():
    runs = sorted(
        (i for i in parse_ics(ICS, NOW) if i.external_id.startswith("run@")),
        key=lambda i: i.starts_at,
    )
    # 3 Dec cancelled, 8 Dec excluded, 10 Dec moved to 19:00, 15 Dec as normal.
    assert [(i.title, i.starts_at.isoformat()) for i in runs] == [
        ("Club run (late)", "2026-12-10T19:00:00+00:00"),
        ("Club run", "2026-12-15T18:00:00+00:00"),
    ]
    # The moved instance keeps the id of the slot it replaces.
    assert runs[0].external_id == "run@google.com/20261210T180000Z"
    assert all(i.extra["recurring"] for i in runs)


def test_all_day_events_are_local_midnight_to_midnight():
    trip = by_title()["Weekend away"]
    assert trip.extra["all_day"] is True
    assert trip.starts_at == datetime(2026, 12, 5, 0, 0, tzinfo=UTC)
    assert trip.ends_at == datetime(2026, 12, 7, 0, 0, tzinfo=UTC)  # DTEND is exclusive
    bins = by_title()["Bin day"]  # no DTEND: one day
    assert bins.ends_at == datetime(2026, 12, 12, 0, 0, tzinfo=UTC)
    assert bins.status == "confirmed"


def test_summer_times_convert_with_bst():
    ics = ICS.replace(
        b"20261203T090000\r\nDTEND;TZID=Europe/London:20261203T093000",
        b"20260603T090000\r\nDTEND;TZID=Europe/London:20260603T093000",
    )
    e = {i.title: i for i in parse_ics(ics, datetime(2026, 6, 2, 12, tzinfo=UTC))}["Dentist"]
    assert e.starts_at == datetime(2026, 6, 3, 8, 0, tzinfo=UTC)


URL = "https://calendar.google.com/calendar/ical/me/private-SECRET/basic.ics"


def test_fetch_error_with_the_secret_path_in_it_is_replaced(monkeypatch):
    # http.client quotes the path alone when the URL is bad, e.g. a pasted newline.
    def bad_url(req, timeout):
        raise ValueError(
            "URL can't contain control characters. '/calendar/ical/me/private-SECRET/basic.ics\\n'"
        )

    monkeypatch.setattr("urllib.request.urlopen", bad_url)
    with pytest.raises(RuntimeError) as exc:
        calendar.fetch(URL)
    assert "SECRET" not in str(exc.value) and "ValueError" in str(exc.value)
    assert exc.value.__cause__ is None and exc.value.__suppress_context__


def test_a_body_that_isnt_a_calendar_fails_without_echoing_it(monkeypatch):
    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"<html>Sign in PRIVATE-PAGE</html>"

    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout: Resp())
    with pytest.raises(RuntimeError, match="didn't parse") as exc:
        calendar.fetch(URL)
    assert "PRIVATE-PAGE" not in str(exc.value)


def test_trailing_newline_in_the_secret_is_ignored(monkeypatch):
    seen = {}

    def capture(req, timeout):
        seen["url"] = req.full_url
        raise OSError("refused")

    monkeypatch.setattr("urllib.request.urlopen", capture)
    with pytest.raises(RuntimeError):
        calendar.fetch(URL + "\n")
    assert seen["url"] == URL


DECLINED = (Path(__file__).parent / "fixtures" / "calendar" / "declined.ics").read_bytes()


def titles(me):
    return [(i.title, i.starts_at.date().isoformat()) for i in parse_ics(DECLINED, NOW, me)]


def test_events_the_owner_declined_are_dropped():
    # A daily series declined whole, and one instance of a weekly declined on its own.
    # Someone else declining (Lunch) doesn't count; the address matches in any case.
    assert titles("me@example.com") == [("Lunch", "2026-12-04"), ("Weekly", "2026-12-05")]


def test_without_an_owner_nothing_is_dropped_for_declining():
    got = titles(None)
    assert ("Weekly", "2026-12-12") in got
    assert sum(t == "Old stand-up" for t, _ in got) == 13  # 3-15 Dec: daily from 3 Dec


@pytest.mark.parametrize(
    ("url", "owner"),
    [
        (
            "https://calendar.google.com/calendar/ical/Me%40Example.com/private-x/basic.ics",
            "me@example.com",
        ),
        (
            "https://calendar.google.com/calendar/ical/me@example.com/private-x/basic.ics\n",
            "me@example.com",
        ),
        (URL, None),  # no @: not an email
        ("https://example.com/feed.ics", None),
        ("https://example.com/ical", None),
    ],
)
def test_calendar_owner_from_the_secret_address(url, owner):
    assert calendar.calendar_owner(url) == owner


def test_fetch_passes_the_owner_through(monkeypatch):
    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return DECLINED

    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout: Resp())
    url = "https://calendar.google.com/calendar/ical/me%40example.com/private-x/basic.ics"
    assert "Old stand-up" not in {i.title for i in calendar.fetch(url, NOW)}
