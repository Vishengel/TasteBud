import asyncio
import datetime

import pytest

from application.event_scanner.event_sources.event_source_base import EventSourceType
from application.event_scanner.show_scan import scan_shows
from domain.events.models import Artist, Event, Venue
from tests.infrastructure.lastfm.test_relevancy_score import FakeLastFMClient


class FakeEventSource:
    event_source_type = EventSourceType.PODIUMINFO

    def __init__(self, events: list[Event]):
        self.events = events
        self.searches: list[tuple[datetime.date | None, str | None]] = []

    async def find_events(self, start_date: datetime.date | None = None, genre: str | None = None) -> list[Event]:
        self.searches.append((start_date, genre))
        return self.events

    def get_genres(self) -> list[str]:
        return ["metal"]


def make_event(artist_name: str, day: int) -> Event:
    # No venue location, so no distance gets geocoded
    return Event(artists=[Artist(name=artist_name)], date=datetime.date(2026, 12, day), venue=Venue(name="Vera"))


@pytest.fixture
def event_source() -> FakeEventSource:
    return FakeEventSource([make_event("Sunn O)))", 20), make_event("Boris", 22), make_event("Earth", 18)])


def test_shows_without_lastfm_are_soonest_first(event_source: FakeEventSource):
    shows = asyncio.run(
        scan_shows(
            event_sources={EventSourceType.PODIUMINFO: event_source},
            genre_by_source={EventSourceType.PODIUMINFO: "metal"},
            start_date=datetime.date(2026, 12, 15),
        )
    )

    pytest.assume([show.event.artists[0].name for show in shows] == ["Earth", "Sunn O)))", "Boris"])
    pytest.assume(all(show.hype is None and show.distance_km is None for show in shows))
    pytest.assume(event_source.searches == [(datetime.date(2026, 12, 15), "metal")])


def test_shows_with_lastfm_are_highest_hype_first(event_source: FakeEventSource):
    lastfm_client = FakeLastFMClient(
        top_artists=[Artist(name="Boris", playcount=200), Artist(name="Sunn O)))", playcount=50)],
        similar_artists={"Boris": ["Earth"]},
    )

    shows = asyncio.run(
        scan_shows(
            event_sources={EventSourceType.PODIUMINFO: event_source},
            genre_by_source={EventSourceType.PODIUMINFO: None},
            start_date=datetime.date(2026, 12, 15),
            lastfm_username="alice",
            lastfm_client=lastfm_client,
        )
    )

    actual = [(show.event.artists[0].name, show.hype) for show in shows]
    expected = [("Boris", 100), ("Sunn O)))", 25), ("Earth", 0)]
    pytest.assume(actual == expected)
    pytest.assume(shows[2].similar_to == ["Boris"])
