"""Google calendar: the next 14 days from the calendar's secret iCal address, as events.

The address is a password (anyone holding it can read the calendar), so it never
appears in an item, a log line or an error this module raises.
"""

import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import icalendar
import recurring_ical_events

from .models import Item

WINDOW = timedelta(days=14)
DEFAULT_TZ = "Europe/London"
# iCal gives no link to the event itself, so link to the day in Google Calendar.
DAY_URL = "https://calendar.google.com/calendar/r/day/{d.year}/{d.month}/{d.day}"


# --- pure parsing ---------------------------------------------------------


def calendar_tz(cal: icalendar.Calendar) -> ZoneInfo:
    """The calendar's own zone (Google sets X-WR-TIMEZONE), for all-day events and 'today'."""
    name = str(cal.get("X-WR-TIMEZONE") or DEFAULT_TZ)
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo(DEFAULT_TZ)


def _as_aware(value: date | datetime, tz: ZoneInfo) -> datetime:
    """A DTSTART/DTEND value as an aware datetime. All-day dates become local midnight;
    a floating time (no zone) is read in the calendar's zone."""
    if not isinstance(value, datetime):
        return datetime.combine(value, time(), tz)
    return value if value.tzinfo else value.replace(tzinfo=tz)


def calendar_owner(ics_url: str) -> str | None:
    """The calendar's ID from its secret address (/calendar/ical/<id>/private-.../basic.ics).
    For a person's own calendar that's their email, which is how they appear as an
    attendee. None if the address doesn't have that shape: then nothing is skipped."""
    parts = urllib.parse.urlsplit(ics_url.strip()).path.split("/")
    try:
        owner = urllib.parse.unquote(parts[parts.index("ical") + 1]).lower()
    except (ValueError, IndexError):
        return None
    return owner if "@" in owner else None


def declined_by(event, me: str | None) -> bool:
    """True if `me` is an attendee who said no. Google keeps declined invites in the
    secret feed (the app hides them), so without this they'd show as real plans."""
    if not me:
        return False
    attendees = event.get("ATTENDEE", [])
    for a in attendees if isinstance(attendees, list) else [attendees]:
        address = str(a).lower().removeprefix("mailto:")
        if address == me and str(a.params.get("PARTSTAT", "")).upper() == "DECLINED":
            return True
    return False


def parse_event(
    event, tz: ZoneInfo, recurring_uids: set[str], me: str | None = None
) -> Item | None:
    """One expanded event instance, or None if it's cancelled or `me` declined it."""
    if str(event.get("STATUS", "")).upper() == "CANCELLED" or declined_by(event, me):
        return None
    start_raw = event.decoded("DTSTART")
    all_day = not isinstance(start_raw, datetime)
    starts_at = _as_aware(start_raw, tz)
    if "DTEND" in event:
        ends_at = _as_aware(event.decoded("DTEND"), tz)
    elif "DURATION" in event:
        ends_at = starts_at + event.decoded("DURATION")
    else:
        # RFC 5545: no end means a one-day event for a date, an instant for a time.
        ends_at = starts_at + timedelta(days=1) if all_day else starts_at

    # One row per instance: a recurring event's instances share a UID, and an
    # override carries RECURRENCE-ID (the slot it replaces), so key on that. (The
    # expander stamps RECURRENCE-ID on every instance, so it can't say "recurring".)
    instance = event.decoded("RECURRENCE-ID") if "RECURRENCE-ID" in event else start_raw
    instance_key = _as_aware(instance, tz).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    local_day = starts_at.astimezone(tz).date()
    return Item(
        source="calendar",
        external_id=f"{event.get('UID')}/{instance_key}",
        kind="event",
        title=str(event.get("SUMMARY") or "(no title)"),
        status=str(event.get("STATUS") or "CONFIRMED").lower(),
        due=local_day,
        url=DAY_URL.format(d=local_day),
        extra={
            "all_day": all_day,
            "location": str(event.get("LOCATION") or ""),
            "recurring": str(event.get("UID")) in recurring_uids,
        },
        source_updated_at=(
            event.decoded("LAST-MODIFIED").astimezone(UTC) if "LAST-MODIFIED" in event else None
        ),
        starts_at=starts_at.astimezone(UTC),
        ends_at=ends_at.astimezone(UTC),
    )


def parse_ics(text: str | bytes, now: datetime, me: str | None = None) -> list[Item]:
    """Events overlapping [start of today, start of today + 14 days), in the calendar's zone,
    less any `me` (the owner's email) declined."""
    cal = icalendar.Calendar.from_ical(text)
    tz = calendar_tz(cal)
    today = now.astimezone(tz).date()
    window_start = datetime.combine(today, time(), tz)
    recurring_uids = {str(e.get("UID")) for e in cal.walk("VEVENT") if "RRULE" in e}
    instances = recurring_ical_events.of(cal).between(window_start, window_start + WINDOW)
    items = [parse_event(e, tz, recurring_uids, me) for e in instances]
    return sorted((i for i in items if i), key=lambda i: (i.starts_at, i.external_id))


# --- network edge ---------------------------------------------------------


def fetch(ics_url: str, now: datetime | None = None) -> list[Item]:
    """Errors leave here with a fixed message: library errors can quote the URL's
    secret path, or the body (a login page, say), and the message lands in runs.note."""
    try:
        req = urllib.request.Request(ics_url.strip(), headers={"User-Agent": "hub-ingest"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"calendar fetch failed: HTTP {exc.code}") from None
    except Exception as exc:  # noqa: BLE001 - replaced by a message that can't carry the URL
        raise RuntimeError(f"calendar fetch failed ({type(exc).__name__})") from None
    try:
        return parse_ics(body, now or datetime.now(UTC), calendar_owner(ics_url))
    except Exception as exc:  # noqa: BLE001 - same reason: the body is the calendar
        raise RuntimeError(f"calendar feed didn't parse ({type(exc).__name__})") from None
