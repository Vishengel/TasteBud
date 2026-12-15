import asyncio
import logging
from asyncio import CancelledError
from collections.abc import Callable
from enum import Enum
from functools import partial
from typing import ClassVar

from application.event_scanner.relevancy.relevancy_score import RelevancyScore, RelevancyScoreSource
from domain.events.models import Artist, Event
from infrastructure.lastfm.client import LastFMClient, Period

logger = logging.getLogger(__name__)

N_SIMILAR_SOURCE_ARTISTS: int = 25  # Each source artist costs one LastFM call on the first load; results are cached
N_SIMILAR_ARTISTS_PER_SOURCE: int = 20


def build_similar_artist_map(
    top_artist_names: list[str], get_similar_artist_names: Callable[[str], list[str]]
) -> dict[str, list[str]]:
    """
    Map each artist similar to one of the top artists to the top artists it resembles, most played first.

    :param top_artist_names: Top artist names, most played first.
    :param get_similar_artist_names: Returns the names of the artists similar to the given artist.
    :return: Casefolded similar artist name to top artist names. Top artists themselves are left out.
    """
    top_artist_keys = {name.casefold() for name in top_artist_names}
    similar_artist_map: dict[str, list[str]] = {}
    for top_artist_name in top_artist_names[:N_SIMILAR_SOURCE_ARTISTS]:
        for similar_artist_name in get_similar_artist_names(top_artist_name):
            similar_artist_key = similar_artist_name.casefold()
            if similar_artist_key not in top_artist_keys:
                similar_artist_map.setdefault(similar_artist_key, []).append(top_artist_name)
    return similar_artist_map


class LastFMPeriodOption(str, Enum):
    OVERALL = "Overall"
    SEVEN_DAYS = "7 days"
    ONE_MONTH = "1 month"
    THREE_MONTHS = "3 months"
    SIX_MONTHS = "6 months"
    TWELVE_MONTHS = "12 months"


class LastFMRelevancyScore(RelevancyScore):
    PERIOD_MAPPING: ClassVar[dict[LastFMPeriodOption, Period]] = {
        LastFMPeriodOption.OVERALL: Period.OVERALL,
        LastFMPeriodOption.SEVEN_DAYS: Period.SEVENDAYS,
        LastFMPeriodOption.ONE_MONTH: Period.ONEMONTH,
        LastFMPeriodOption.THREE_MONTHS: Period.THREEMONTHS,
        LastFMPeriodOption.SIX_MONTHS: Period.SIXMONTHS,
        LastFMPeriodOption.TWELVE_MONTHS: Period.TWELVEMONTHS,
    }

    source = RelevancyScoreSource.LASTFM
    active: bool
    weight: ClassVar[float] = 1.0

    def __init__(self, lastfm_client: LastFMClient | None = None):
        self.lastfm_client = lastfm_client or LastFMClient.from_config()
        self.active = False
        self.period = LastFMPeriodOption.TWELVE_MONTHS
        self.username: str | None = None
        self.top_artists: list[Artist] = []
        self.top_artists_map: dict[str, Artist] = {}
        self.similar_artist_map: dict[str, list[str]] = {}
        self._loaded_for: tuple[str, LastFMPeriodOption] | None = None
        self._loading_for: tuple[str, LastFMPeriodOption] | None = None
        self._load_top_artists_task: asyncio.Task | None = None

    @property
    def artists_loaded(self) -> bool:
        return self.username is not None and self._loaded_for == (self.username, self.period)

    async def load_top_artists(self) -> None:
        """Load the top artists of the current username and period, unless they are loaded already."""
        if not self.username or self.artists_loaded:
            return
        await self._load_lastfm_top_artists(self.username, self.period)

    # ToDo: remove set_period and the task machinery below with the NiceGUI pages; the JSON API uses load_top_artists
    def set_period(self, period: LastFMPeriodOption) -> None:
        self.period = period
        self.prepare_top_artists()

    def prepare_top_artists(self):
        if not self.active or not self.username:
            self._cancel_loading_if_running()
            return

        target = (self.username, self.period)
        if self._loaded_for == target or (self.loading_top_artists and self._loading_for == target):
            return

        self._cancel_loading_if_running()
        self._loading_for = target
        self._load_top_artists_task = asyncio.create_task(self._load_lastfm_top_artists(*target))

    def _cancel_loading_if_running(self) -> None:
        if self.loading_top_artists and self._load_top_artists_task is not None:
            self._load_top_artists_task.cancel()

    def get_score(self, event: Event) -> float:
        if not self.username:
            logger.warning("No username set for the LastFM relevancy scorer. Returning score of 0.0")
            return 0.0

        if not self.artists_loaded or len(self.top_artists) == 0:
            logger.warning("LastFM top artists have not been loaded yet. Returning score of 0.0")
            return 0.0

        for artist in event.artists:
            lastfm_artist = self.top_artists_map.get(artist.name.casefold(), None)
            artist.playcount = lastfm_artist.playcount if lastfm_artist else 0

        top_artist_playcount = self.top_artist_playcount
        if top_artist_playcount == 0:
            raise ValueError(f"{top_artist_playcount} should not be 0")

        return 100 * sum(artist.playcount for artist in event.artists if artist.playcount) / top_artist_playcount

    def get_similar_top_artist_names(self, event: Event, max_names: int = 3) -> list[str]:
        if not self.artists_loaded:
            return []
        similar_top_artist_names = [
            top_artist_name
            for artist in event.artists
            if artist.name.casefold() not in self.top_artists_map
            for top_artist_name in self.similar_artist_map.get(artist.name.casefold(), [])
        ]
        return list(dict.fromkeys(similar_top_artist_names))[:max_names]

    @classmethod
    def to_api_period(cls, period: LastFMPeriodOption) -> Period:
        return cls.PERIOD_MAPPING[period]

    @property
    def top_artist_playcount(self) -> int:
        if not self.artists_loaded or len(self.top_artists) == 0:
            logger.warning("LastFM top artists have not been loaded yet. Returning top artist playcount of 0")
            return 0
        playcount = self.top_artists[0].playcount
        return playcount if playcount else 0

    @property
    def loading_top_artists(self) -> bool:
        return self._load_top_artists_task is not None and not self._load_top_artists_task.done()

    async def _load_lastfm_top_artists(self, username: str, period: LastFMPeriodOption):
        try:
            logger.info("Loading top artists for user %s in period %s...", username, period)
            top_artists = await asyncio.to_thread(
                self.lastfm_client.get_top_artists_for_user,
                username=username,
                period=self.to_api_period(period),
            )
            similar_artist_map = await asyncio.to_thread(
                build_similar_artist_map,
                [artist.name for artist in top_artists],
                partial(self.lastfm_client.get_similar_artists, limit=N_SIMILAR_ARTISTS_PER_SOURCE),
            )
        except CancelledError:
            logger.info("Cancelled loading top artists for user %s in period %s", username, period)
            raise

        self.top_artists = top_artists
        self.top_artists_map = {artist.name.casefold(): artist for artist in top_artists}
        self.similar_artist_map = similar_artist_map
        self._loaded_for = (username, period)
        logger.info("Finished loading top artists for user %s in period %s", username, period)
