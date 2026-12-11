import datetime

import pytest

from domain.events.calendar import _fold_line, build_ics_calendar
from domain.events.models import Artist, Event, Location, Venue

CREATED_AT = datetime.datetime(2026, 12, 11, 8, 0, tzinfo=datetime.UTC)


def _make_event() -> Event:
    return Event(
        artists=[Artist(name="Boris"), Artist(name="Support; Act")],
        date=datetime.date(2026, 12, 12),
        venue=Venue(name="Vera", location=Location(street="Oosterstraat", street_number="44", city="Groningen")),
        url="https://www.podiuminfo.nl/concert/1/boris/",
    )


def test_calendar_has_an_all_day_event_with_escaped_text():
    calendar = build_ics_calendar([_make_event()], created_at=CREATED_AT)
    lines = calendar.split("\r\n")

    pytest.assume(lines[0] == "BEGIN:VCALENDAR")
    pytest.assume("DTSTART;VALUE=DATE:20261212" in lines)
    pytest.assume("DTEND;VALUE=DATE:20261213" in lines)
    pytest.assume("SUMMARY:Boris\\, Support\; Act @ Vera" in lines)
    pytest.assume("LOCATION:Vera\\, Oosterstraat 44\\, Groningen" in lines)
    pytest.assume("DTSTAMP:20261211T080000Z" in lines)
    pytest.assume(calendar.endswith("END:VCALENDAR\r\n"))


def test_long_lines_are_folded_within_75_octets():
    line = "SUMMARY:" + "Sunn O))) é " * 20

    folded = _fold_line(line)

    pytest.assume(all(len(part.encode()) <= 75 for part in folded.split("\r\n")))
    pytest.assume(folded.replace("\r\n ", "") == line)
