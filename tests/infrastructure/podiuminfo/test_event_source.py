import asyncio
import datetime
from pathlib import Path

import pytest
from diskcache import Cache

from domain.events.models import Artist, Event, Location, Venue
from infrastructure.podiuminfo.data_model import PodiuminfoInputGenre, PodiuminfoQueryParams
from infrastructure.podiuminfo.event_source import PodiuminfoEventSource
from infrastructure.podiuminfo.scraping.event_scraper import PodiuminfoEventScraper


class FakeEventScraper(PodiuminfoEventScraper):
    """Scraper that returns one fixed event and records every query instead of crawling."""

    def __init__(self, events: list[Event]):
        self.events = events
        self.queries: list[PodiuminfoQueryParams] = []

    async def scrape_events(self, query_params: PodiuminfoQueryParams) -> list[Event]:
        self.queries.append(query_params)
        return self.events


@pytest.fixture
def scraper() -> FakeEventScraper:
    venue = Venue(name="Vera", location=Location(city="Groningen"))
    return FakeEventScraper([Event(artists=[Artist(name="Boris")], date=datetime.date(2026, 12, 12), venue=venue)])


def test_second_scan_for_the_same_date_and_genre_is_served_from_cache(scraper: FakeEventScraper, tmp_path: Path):
    source = PodiuminfoEventSource(event_scraper=scraper, cache=Cache(tmp_path))
    start_date = datetime.date(2026, 12, 11)

    first = asyncio.run(source.find_events(start_date=start_date, genre="Soul/Rnb/Hiphop"))
    second = asyncio.run(source.find_events(start_date=start_date, genre="Soul/Rnb/Hiphop"))

    pytest.assume(first == second)
    pytest.assume(len(scraper.queries) == 1)
    pytest.assume(scraper.queries[0].input_genre == PodiuminfoInputGenre.SOUL_RNB_HIPHOP)


def test_other_genre_is_scanned_again(scraper: FakeEventScraper, tmp_path: Path):
    source = PodiuminfoEventSource(event_scraper=scraper, cache=Cache(tmp_path))
    start_date = datetime.date(2026, 12, 11)

    asyncio.run(source.find_events(start_date=start_date))
    asyncio.run(source.find_events(start_date=start_date, genre="Metal"))

    assert len(scraper.queries) == 2
