import logging
from datetime import datetime, timedelta

from application.music_provider import MusicProvider
from domain.playlists.models import Track
from domain.text import normalize_name
from infrastructure.storage.play_repository import PlayedTrack, PlayRepository

logger = logging.getLogger(__name__)

N_HISTORY_TRACKS: int = 50
# "A year ago": the half year around twelve months back
FORGOTTEN_FAVOURITES_WINDOW: tuple[timedelta, timedelta] = (timedelta(days=455), timedelta(days=275))
FORGOTTEN_FAVOURITES_QUIET_PERIOD: timedelta = timedelta(days=90)
FORGOTTEN_FAVOURITES_MIN_PLAYS: int = 3
NEW_DISCOVERIES_PERIOD: timedelta = timedelta(days=30)
NEW_DISCOVERIES_MIN_PLAYS: int = 2
NO_MATCH_RETRY_AFTER: timedelta = timedelta(days=30)  # A song missing from Spotify may be added later


class HistoryTrackFinder:
    """Turns the listening history into Spotify tracks, searching Spotify for plays that only LastFM knows."""

    def __init__(self, play_repository: PlayRepository, provider: MusicProvider):
        self.play_repository = play_repository
        self.provider = provider

    def get_forgotten_favourites(self, user_id: str, now: datetime) -> list[Track]:
        window_start, window_end = (now - ago for ago in FORGOTTEN_FAVOURITES_WINDOW)
        played_tracks = self.play_repository.get_most_played_tracks(
            user_id,
            start=window_start,
            end=window_end,
            min_plays=FORGOTTEN_FAVOURITES_MIN_PLAYS,
            limit=N_HISTORY_TRACKS,
            not_played_since=now - FORGOTTEN_FAVOURITES_QUIET_PERIOD,
        )
        return self._resolve_tracks(played_tracks, now)

    def get_new_discoveries(self, user_id: str, now: datetime) -> list[Track]:
        period_start = now - NEW_DISCOVERIES_PERIOD
        played_tracks = self.play_repository.get_most_played_tracks(
            user_id,
            start=period_start,
            end=now,
            min_plays=NEW_DISCOVERIES_MIN_PLAYS,
            limit=N_HISTORY_TRACKS,
            first_played_since=period_start,
        )
        return self._resolve_tracks(played_tracks, now)

    def _resolve_tracks(self, played_tracks: list[PlayedTrack], now: datetime) -> list[Track]:
        tracks = [track for played_track in played_tracks if (track := self._resolve_track(played_track, now))]
        logger.info("Found %s of %s history tracks on Spotify", len(tracks), len(played_tracks))
        return tracks

    def _resolve_track(self, played_track: PlayedTrack, now: datetime) -> Track | None:
        artist_names = [played_track.artist_name]
        if played_track.spotify_track_uri:
            return Track(uri=played_track.spotify_track_uri, name=played_track.track_name, artist_names=artist_names)

        artist_key, track_key = normalize_name(played_track.artist_name), normalize_name(played_track.track_name)
        cached_match = self.play_repository.get_spotify_track_match(
            artist_key,
            track_key,
            no_match_retry_after=now - NO_MATCH_RETRY_AFTER,
        )
        if cached_match is not None:
            if cached_match.spotify_track_uri is None:
                return None
            return Track(uri=cached_match.spotify_track_uri, name=played_track.track_name, artist_names=artist_names)

        track = self.provider.search_track(artist_name=played_track.artist_name, track_name=played_track.track_name)
        self.play_repository.save_spotify_track_match(
            artist_key,
            track_key,
            spotify_track_uri=track.uri if track else None,
            matched_at=now,
        )
        return track
