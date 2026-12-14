import logging
from collections.abc import Iterator
from datetime import UTC, datetime
from enum import Enum
from functools import cached_property

from diskcache import Cache
from pydantic_settings import BaseSettings
from pylast import (
    PERIOD_1MONTH,
    PERIOD_3MONTHS,
    PERIOD_6MONTHS,
    PERIOD_7DAYS,
    PERIOD_12MONTHS,
    PERIOD_OVERALL,
    LastFMNetwork,
    MalformedResponseError,
    NetworkError,
    WSError,
    md5,
)

from domain.events.models import Artist
from domain.listening_history.models import Play, PlaySource
from infrastructure.lastfm.config import CONFIG

logger = logging.getLogger(__name__)


class Period(str, Enum):
    OVERALL = PERIOD_OVERALL
    SEVENDAYS = PERIOD_7DAYS
    ONEMONTH = PERIOD_1MONTH
    THREEMONTHS = PERIOD_3MONTHS
    SIXMONTHS = PERIOD_6MONTHS
    TWELVEMONTHS = PERIOD_12MONTHS


class LastFMClient:
    artist_cache = Cache(CONFIG.cache_dir / "lastfm_similar_artists")

    def __init__(self, api_key: str, api_secret: str, username: str, password: str):
        self._api_key = api_key
        self._api_secret = api_secret
        self._username = username
        self._password = password

    @cached_property
    def network(self) -> LastFMNetwork:
        # Created on first use: connecting logs in to LastFM, which every page visit would otherwise pay for
        return LastFMNetwork(
            api_key=self._api_key,
            api_secret=self._api_secret,
            username=self._username,
            password_hash=md5(self._password),
        )

    def get_similar_artists(self, artist_name: str, limit: int | None = 10) -> list[str]:
        cache_key = f"{artist_name}{limit}" if limit is not None else artist_name
        cached_response = self.artist_cache.get(cache_key)
        if isinstance(cached_response, list):
            return cached_response

        artist = self.network.get_artist(artist_name)

        try:
            similar_artists = artist.get_similar(limit=limit)
        except (MalformedResponseError, WSError, NetworkError) as e:
            logger.error(f"Error fetching similar artists for {artist_name}: {e}")
            return []

        similar_artist_names = [similar_artist.item.name for similar_artist in similar_artists]
        self.artist_cache.set(cache_key, similar_artist_names)

        return similar_artist_names

    def get_top_artists_for_user(
        self, username: str | None, period: Period = Period.OVERALL, limit: int | None = None
    ) -> list[Artist]:
        if username is None:
            username = self.network.username
        user = self.network.get_user(username=username)

        if period == Period.OVERALL and ((limit is None) or (limit is not None and limit > 1000)):
            # A top_artists request is limited to 1000 items. If limit > 1000 or set to None (== all artists),
            # we retrieve the user library and get the artists from there. This might take a while.
            library = user.get_library()
            items = library.get_artists(limit=limit)
            return [Artist(name=name, playcount=item.playcount) for item in items if (name := item.item.name)]

        if limit is None:
            limit = 1000

        items = user.get_top_artists(period=period.value, limit=limit)
        return [Artist(name=top_item.item.name, playcount=top_item.weight) for top_item in items]

    def fetch_recent_plays(self, lastfm_username: str, user_id: str, since: datetime | None) -> Iterator[Play]:
        """Yield a user's scrobbles after since, or all of them, newest first. Plays belong to TasteBud's user_id."""
        user = self.network.get_user(username=lastfm_username)
        time_from = int(since.timestamp()) + 1 if since else None
        # Limit 0 pages through everything; not cacheable, since the full history is read only once
        played_tracks = user.get_recent_tracks(limit=0, cacheable=False, time_from=time_from, stream=True)
        for played_track in played_tracks:
            artist_name, track_name = played_track.track.artist.name, played_track.track.title
            if not played_track.timestamp or not artist_name or not track_name:
                logger.warning("Skipping LastFM scrobble without time, artist or title: %s", played_track)
                continue
            yield Play(
                user_id=user_id,
                played_at=datetime.fromtimestamp(int(played_track.timestamp), tz=UTC),
                artist_name=artist_name,
                track_name=track_name,
                source=PlaySource.LASTFM,
                album_name=played_track.album,
            )

    @classmethod
    def from_config(cls, config: BaseSettings = CONFIG) -> "LastFMClient":
        return cls(
            config.lastfm_api_key,
            config.lastfm_shared_secret.get_secret_value(),
            config.lastfm_username,
            config.lastfm_password.get_secret_value(),
        )
