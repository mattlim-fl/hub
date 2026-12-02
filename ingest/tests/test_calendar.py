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


def test_fetch_error_does_not_carry_the_address(monkeypatch):
    # The secret address must not reach runs.note via an exception message.
    def refuse(req, timeout):
        raise OSError("connection refused")

    monkeypatch.setattr("urllib.request.urlopen", refuse)
    with pytest.raises(OSError) as exc:
        calendar.fetch("https://calendar.google.com/calendar/ical/x/private-SECRET/basic.ics")
    assert "SECRET" not in str(exc.value)
