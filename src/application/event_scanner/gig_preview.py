import logging
from dataclasses import dataclass
from typing import Protocol

from domain.events.models import Event
from domain.playlists.models import Playlist

logger = logging.getLogger(__name__)

MAX_PREVIEW_ARTISTS: int = 40  # Keeps a preview playlist around two to three hours long


class PreviewTrackSource(Protocol):
    def find_top_track_uris_for_artist(self, artist_name: str, n_tracks: int) -> list[str]: ...

    def create_playlist(self, name: str, track_uris: list[str], description: str) -> Playlist: ...


@dataclass
class GigPreview:
    playlist: Playlist
    found_artist_names: list[str]
    missing_artist_names: list[str]


def get_preview_artist_names(events: list[Event], max_artists: int = MAX_PREVIEW_ARTISTS) -> list[str]:
    artist_names_by_key: dict[str, str] = {}
    for event in events:
        for artist in event.artists:
            artist_names_by_key.setdefault(artist.name.casefold(), artist.name)
    return list(artist_names_by_key.values())[:max_artists]


def build_gig_preview_description(n_artists: int, first_date_label: str) -> str:
    return f"Top tracks of {n_artists} artists playing near you from {first_date_label}."


def create_gig_preview(
    source: PreviewTrackSource,
    events: list[Event],
    playlist_name: str,
    n_tracks_per_artist: int = 2,
) -> GigPreview:
    """
    Create a playlist with the top tracks of the artists playing the given events, in the order of the events.

    :raises ValueError: If none of the artists can be found, so no empty playlist gets created.
    """
    track_uris: list[str] = []
    found_artist_names: list[str] = []
    missing_artist_names: list[str] = []

    for artist_name in get_preview_artist_names(events):
        if artist_track_uris := source.find_top_track_uris_for_artist(artist_name, n_tracks_per_artist):
            found_artist_names.append(artist_name)
            track_uris.extend(uri for uri in artist_track_uris if uri not in track_uris)
        else:
            missing_artist_names.append(artist_name)

    if not track_uris:
        raise ValueError(f"None of the {len(missing_artist_names)} artists could be found on the streaming platform")

    logger.info("Found %s of %s artists", len(found_artist_names), len(found_artist_names) + len(missing_artist_names))
    first_date_label = min(event.date for event in events).strftime("%d %B")
    description = build_gig_preview_description(len(found_artist_names), first_date_label)
    playlist = source.create_playlist(playlist_name, track_uris, description)
    return GigPreview(playlist, found_artist_names, missing_artist_names)
