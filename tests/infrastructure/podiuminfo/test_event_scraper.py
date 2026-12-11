import asyncio
from collections.abc import Iterable, Sequence
from pathlib import Path

import httpx
import pytest

from infrastructure.http.http_client import HttpResponse
from infrastructure.podiuminfo.data_model import PodiuminfoQueryParams
from infrastructure.podiuminfo.scraping.event_scraper import PodiuminfoEventScraper
from infrastructure.scrape.async_scrape_engine import AsyncScrapeEngine, ScrapeTask

FIXTURES_PATH = Path(__file__).parents[2] / "fixtures" / "podiuminfo"


class FakeScrapeEngine(AsyncScrapeEngine):
    """Serves one queued batch of responses per call and records the requested pages."""

    def __init__(self, batches: Sequence[Sequence[HttpResponse | None]]):
        super().__init__(http_client=None, per_batch_crawl_delay=PodiuminfoEventScraper.SAFE_CRAWL_DELAY)
        self.batches = list(batches)
        self.requested_pages: list[int] = []

    async def scrape_multiple(self, scrape_tasks: Iterable[ScrapeTask]) -> Iterable[HttpResponse | None]:
        self.requested_pages.extend(task.params["page"] for task in scrape_tasks if task.params)
        return self.batches.pop(0)


def test_scrape_events_pages_until_a_page_has_no_events():
    agenda_page = httpx.Response(200, text=(FIXTURES_PATH / "agenda_page.html").read_text())
    no_results_page = httpx.Response(200, text=(FIXTURES_PATH / "no_results_page.html").read_text())
    engine = FakeScrapeEngine([[agenda_page], [agenda_page], [no_results_page]])

    events = asyncio.run(PodiuminfoEventScraper(engine).scrape_events(PodiuminfoQueryParams()))

    pytest.assume(len(events) == 2)  # One of the two fixture events has no performer and is dropped
    pytest.assume(engine.requested_pages == [1, 2, 3])


def test_scrape_events_skips_failed_requests_instead_of_crashing():
    agenda_page = httpx.Response(200, text=(FIXTURES_PATH / "agenda_page.html").read_text())
    engine = FakeScrapeEngine([[agenda_page], [None]])

    events = asyncio.run(PodiuminfoEventScraper(engine).scrape_events(PodiuminfoQueryParams()))

    assert len(events) == 1
