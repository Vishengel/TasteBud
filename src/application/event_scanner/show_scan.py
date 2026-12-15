import asyncio
import datetime
import logging
from dataclasses import dataclass

from application.event_scanner.event_sources.event_source_base import EventSource, EventSourceType
from application.event_scanner.relevancy.distance_relevancy_score import DistanceRelevancyScore
from domain.events.models import Event
from infrastructure.geolocation.geolocator import Geolocator
from infrastructure.lastfm.client import LastFMClient
from infrastructure.lastfm.relevancy_score import LastFMPeriodOption, LastFMRelevancyScore

logger = logging.getLogger(__name__)

__all__ = ["LastFMPeriodOption", "ScoredShow", "scan_shows"]


@dataclass
class ScoredShow:
    event: Event
    hype: int | None  # Percentage of the playcount of the most played LastFM artist. None without LastFM ranking
    similar_to: list[str]  # Most played LastFM artists the show's artists resemble
    distance_km: int | None


async def scan_shows(
    event_sources: dict[EventSourceType, EventSource],
    genre_by_source: dict[EventSourceType, str | None],
    start_date: datetime.date,
    lastfm_username: str | None = None,
    lastfm_period: LastFMPeriodOption = LastFMPeriodOption.TWELVE_MONTHS,
    lastfm_client: LastFMClient | None = None,
    geolocator: Geolocator | None = None,
) -> list[ScoredShow]:
    """Find the shows of the given sources, highest hype first with a LastFM username, else soonest first."""
    lastfm_score = None
    if lastfm_username:
        lastfm_score = LastFMRelevancyScore(lastfm_client=lastfm_client)
        lastfm_score.active = True
        lastfm_score.username = lastfm_username
        lastfm_score.period = lastfm_period

    results = await asyncio.gather(
        *[
            event_sources[source_type].find_events(start_date=start_date, genre=genre)
            for source_type, genre in genre_by_source.items()
        ],
        *([lastfm_score.load_top_artists()] if lastfm_score else []),
    )
    events = [event for result in results[: len(genre_by_source)] for event in result]

    # Distances need a geocoding call per new city, which would block the event loop
    shows = await asyncio.to_thread(_score_shows, events, lastfm_score, DistanceRelevancyScore(geolocator=geolocator))
    if lastfm_score:
        return sorted(shows, key=lambda show: show.hype or 0, reverse=True)
    return sorted(shows, key=lambda show: show.event.date)


def _score_shows(
    events: list[Event],
    lastfm_score: LastFMRelevancyScore | None,
    distance_score: DistanceRelevancyScore,
) -> list[ScoredShow]:
    return [
        ScoredShow(
            event=event,
            hype=round(lastfm_score.get_score(event)) if lastfm_score else None,
            similar_to=lastfm_score.get_similar_top_artist_names(event) if lastfm_score else [],
            distance_km=_get_distance_or_none(distance_score, event),
        )
        for event in events
    ]


def _get_distance_or_none(distance_score: DistanceRelevancyScore, event: Event) -> int | None:
    try:
        return round(distance_score.get_score(event))
    except ValueError:
        logger.warning("Could not determine the distance to %s at %s", event.url, event.venue.name)
        return None
