import datetime

from domain.events.models import Event

ICS_LINE_LIMIT: int = 75  # RFC 5545 folds content lines longer than 75 octets
PRODUCT_ID: str = "-//TasteBud//Event Scanner//EN"


def _escape_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\;").replace(",", "\\,").replace("\n", "\\n")


def _fold_line(line: str) -> str:
    encoded = line.encode()
    if len(encoded) <= ICS_LINE_LIMIT:
        return line

    parts: list[str] = []
    current = ""
    for character in line:
        # Continuation lines start with a space, which counts toward their limit
        limit = ICS_LINE_LIMIT if not parts else ICS_LINE_LIMIT - 1
        if len((current + character).encode()) > limit:
            parts.append(current)
            current = ""
        current += character
    parts.append(current)
    return "\r\n ".join(parts)


def _get_event_uid(event: Event) -> str:
    artist_part = "-".join(artist.name for artist in event.artists)
    venue_part = event.venue.name or ""
    return f"{event.date.isoformat()}-{artist_part}-{venue_part}".replace(" ", "_").casefold() + "@tastebud"


def _build_event_lines(event: Event, created_at: datetime.datetime) -> list[str]:
    summary = ", ".join(artist.name for artist in event.artists)
    if event.venue.name:
        summary += f" @ {event.venue.name}"

    lines = [
        "BEGIN:VEVENT",
        f"UID:{_escape_text(_get_event_uid(event))}",
        f"DTSTAMP:{created_at.strftime('%Y%m%dT%H%M%SZ')}",
        # Sources only give a reliable date, so shows are all-day events
        f"DTSTART;VALUE=DATE:{event.date.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{(event.date + datetime.timedelta(days=1)).strftime('%Y%m%d')}",
        f"SUMMARY:{_escape_text(summary)}",
    ]
    location_parts = [event.venue.name, event.venue.location.to_address_string() if event.venue.location else None]
    if location := ", ".join(part for part in location_parts if part):
        lines.append(f"LOCATION:{_escape_text(location)}")
    if event.url:
        lines.append(f"URL:{event.url}")
    lines.append("END:VEVENT")
    return lines


def build_ics_calendar(events: list[Event], created_at: datetime.datetime | None = None) -> str:
    created_at = created_at or datetime.datetime.now(datetime.UTC)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODUCT_ID}", "CALSCALE:GREGORIAN"]
    for event in events:
        lines.extend(_build_event_lines(event, created_at))
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold_line(line) for line in lines) + "\r\n"
