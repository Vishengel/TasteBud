import datetime
import logging
from typing import ClassVar

from diskcache import Cache

from application.event_scanner.event_sources.event_source_base import EventSource, EventSourceType
from common.config import BaseConfig
from domain.events.models import Event
from infrastructure.podiuminfo.data_model import PodiuminfoInputGenre, PodiuminfoQueryParams
from infrastructure.podiuminfo.scraping.event_scraper import PodiuminfoEventScraper

logger = logging.getLogger(__name__)


class PodiuminfoEventSource(EventSource):
    event_source_type = EventSourceType.PODIUMINFO
    # A full scan takes a minute at our crawl delay, and the agenda changes a few times a day at most
    CACHE_EXPIRY_SECONDS: ClassVar[int] = 6 * 60 * 60

    def __init__(self, event_scraper: PodiuminfoEventScraper | None = None, cache: Cache | None = None):
        self.event_scraper = event_scraper or PodiuminfoEventScraper()
        self.cache = cache if cache is not None else Cache(BaseConfig.cache_dir / "podiuminfo_events")

    async def find_events(
        self,
        start_date: datetime.date | None = None,
        genre: str | None = None,
    ) -> list[Event]:
        start_date = start_date or datetime.date.today()
        cache_key = f"{start_date.isoformat()}|{genre or 'all'}"
        cached_event_dicts = self.cache.get(cache_key)
        if isinstance(cached_event_dicts, list):
            logger.info("Using %s cached Podiuminfo events for %s", len(cached_event_dicts), cache_key)
            return [Event.model_validate(event_dict) for event_dict in cached_event_dicts]

        genre_enum = PodiuminfoInputGenre.from_display_string(genre) if genre else None
        query_params = PodiuminfoQueryParams(
            Date_Year=start_date.year,
            Date_Month=start_date.month,
            Date_Day=start_date.day,
            input_genre=genre_enum,
        )
        events = await self.event_scraper.scrape_events(query_params)
        event_dicts = [event.model_dump(mode="json") for event in events]
        self.cache.set(cache_key, event_dicts, expire=self.CACHE_EXPIRY_SECONDS)
        return events

    def get_genres(self) -> list[str]:
        return PodiuminfoInputGenre.get_genres_as_strings()
