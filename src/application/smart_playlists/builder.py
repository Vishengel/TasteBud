import logging
from datetime import UTC, datetime

from application.listening_history.history_sources import HistoryTrackFinder
from application.music_provider import MusicProvider
from domain.playlists.models import Track
from domain.smart_playlists.models import SmartPlaylist, SourceKind, TrackSource
from domain.smart_playlists.rules import apply_rules
from infrastructure.storage.play_repository import PlayRepository

logger = logging.getLogger(__name__)

HISTORY_SOURCE_KINDS: set[SourceKind] = {SourceKind.FORGOTTEN_FAVOURITES, SourceKind.NEW_DISCOVERIES}


def fetch_source_tracks(
    source: TrackSource,
    user_id: str,
    provider: MusicProvider,
    play_repository: PlayRepository | None,
    now: datetime,
) -> list[Track]:
    if source.kind == SourceKind.PLAYLIST and source.playlist_id:
        return provider.fetch_playlist_tracks(source.playlist_id)
    if source.kind == SourceKind.SAVED_TRACKS:
        return provider.fetch_saved_tracks()
    if source.kind == SourceKind.TOP_TRACKS and source.period:
        return provider.fetch_top_tracks(source.period)
    if source.kind in HISTORY_SOURCE_KINDS:
        if play_repository is None:
            raise ValueError(f"Source {source.label} needs the listening history, but none was given")
        history_track_finder = HistoryTrackFinder(play_repository, provider)
        if source.kind == SourceKind.FORGOTTEN_FAVOURITES:
            return history_track_finder.get_forgotten_favourites(user_id, now)
        return history_track_finder.get_new_discoveries(user_id, now)
    raise ValueError(f"Source kind {source.kind} is not implemented")


def build_smart_playlist_tracks(
    smart_playlist: SmartPlaylist,
    provider: MusicProvider,
    play_repository: PlayRepository | None = None,
    now: datetime | None = None,
) -> list[Track]:
    now = now or datetime.now(UTC)
    # Sources are merged in the order the user listed them, so earlier sources win when a rule cuts tracks
    merged_tracks = [
        track
        for source in smart_playlist.sources
        for track in fetch_source_tracks(source, smart_playlist.user_id, provider, play_repository, now)
    ]
    tracks = apply_rules(merged_tracks, smart_playlist.rules)
    logger.info("Built %s tracks for smart playlist %s from %s", len(tracks), smart_playlist.name, len(merged_tracks))
    return tracks
