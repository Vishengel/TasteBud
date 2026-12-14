import logging

from application.music_provider import MusicProvider
from domain.playlists.models import Track
from domain.smart_playlists.models import SmartPlaylist, SourceKind, TrackSource
from domain.smart_playlists.rules import apply_rules

logger = logging.getLogger(__name__)


def fetch_source_tracks(source: TrackSource, provider: MusicProvider) -> list[Track]:
    if source.kind == SourceKind.PLAYLIST and source.playlist_id:
        return provider.fetch_playlist_tracks(source.playlist_id)
    if source.kind == SourceKind.SAVED_TRACKS:
        return provider.fetch_saved_tracks()
    if source.kind == SourceKind.TOP_TRACKS and source.period:
        return provider.fetch_top_tracks(source.period)
    raise ValueError(f"Source kind {source.kind} is not implemented")


def build_smart_playlist_tracks(smart_playlist: SmartPlaylist, provider: MusicProvider) -> list[Track]:
    # Sources are merged in the order the user listed them, so earlier sources win when a rule cuts tracks
    merged_tracks = [track for source in smart_playlist.sources for track in fetch_source_tracks(source, provider)]
    tracks = apply_rules(merged_tracks, smart_playlist.rules)
    logger.info("Built %s tracks for smart playlist %s from %s", len(tracks), smart_playlist.name, len(merged_tracks))
    return tracks
