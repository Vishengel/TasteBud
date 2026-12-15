import logging
from dataclasses import dataclass

from application.music_provider import MusicProvider
from domain.playlists.models import Playlist, Track
from domain.playlists.tracklist import TracklistEntry, get_bare_track_name, get_primary_artist_name
from domain.smart_playlists.rules import deduplicate_tracks
from infrastructure.spotify.config import TASTEBUD_PLAYLIST_WATERMARK

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TracklistMatch:
    entry: TracklistEntry
    track: Track | None


def _get_search_queries(entry: TracklistEntry) -> list[tuple[str, str]]:
    """Artist and track name pairs to search, most exact first; each costs one search call."""
    queries: list[tuple[str, str]] = []
    for artist_name, track_name in [(entry.artist_name, entry.track_name), (entry.track_name, entry.artist_name)]:
        primary_artist_name = get_primary_artist_name(artist_name)
        for query in [(primary_artist_name, track_name), (primary_artist_name, get_bare_track_name(track_name))]:
            if query[1] and query not in queries:
                queries.append(query)
    return queries


def find_track(provider: MusicProvider, entry: TracklistEntry) -> Track | None:
    if entry.is_unreleased:
        return None
    for artist_name, track_name in _get_search_queries(entry):
        if track := provider.search_track(artist_name=artist_name, track_name=track_name):
            return track
    logger.info("No track found for tracklist line %s", entry.line)
    return None


def match_tracklist(provider: MusicProvider, entries: list[TracklistEntry]) -> list[TracklistMatch]:
    return [TracklistMatch(entry=entry, track=find_track(provider, entry)) for entry in entries]


def create_playlist_from_tracks(provider: MusicProvider, name: str, tracks: list[Track]) -> Playlist:
    # A set can play a track twice, but a playlist to listen back needs it once
    unique_tracks = deduplicate_tracks(tracks)
    description = f"Made from a pasted tracklist. {TASTEBUD_PLAYLIST_WATERMARK}"
    playlist = provider.create_playlist(name=name, description=description)
    provider.replace_playlist_tracks(playlist.id, [track.uri for track in unique_tracks])
    logger.info("Created playlist %s with %s tracks from a tracklist", playlist.id, len(unique_tracks))
    return playlist
