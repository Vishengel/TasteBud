import logging
from typing import Any

from domain.playlists.models import Playlist, TopTracksPeriod, Track
from domain.text import normalize_name
from infrastructure.spotify.client import SpotifyClient
from infrastructure.spotify.models import SpotifyPlaylist
from infrastructure.spotify.time_range import TimeRange

logger = logging.getLogger(__name__)

TIME_RANGE_PER_PERIOD: dict[TopTracksPeriod, TimeRange] = {
    TopTracksPeriod.SHORT: TimeRange.SHORT,
    TopTracksPeriod.MEDIUM: TimeRange.MEDIUM,
    TopTracksPeriod.LONG: TimeRange.LONG,
}


def _get_track_from_track_dict(track_dict: dict[str, Any]) -> Track:
    return Track(
        uri=track_dict["uri"],
        name=track_dict.get("name") or "",
        artist_names=[artist["name"] for artist in track_dict.get("artists") or [] if artist.get("name")],
        album_name=(track_dict.get("album") or {}).get("name") or "",
        isrc=(track_dict.get("external_ids") or {}).get("isrc"),
        duration_ms=track_dict.get("duration_ms"),
    )


def _get_track_from_item(item: dict[str, Any]) -> Track | None:
    # Playlist entries hold the track under "item" since February 2026, saved tracks still under "track"
    track_dict = item.get("item") or item.get("track")
    # Tracks that were removed from Spotify come back as an empty entry
    if not track_dict or not track_dict.get("uri"):
        return None
    return _get_track_from_track_dict(track_dict)


def _get_playlist_from_playlist_dict(playlist_dict: dict[str, Any]) -> Playlist:
    spotify_playlist = SpotifyPlaylist.from_spotify_playlist_dict(playlist_dict)
    return Playlist(
        id=spotify_playlist.id,
        name=spotify_playlist.name,
        external_url=spotify_playlist.external_url,
        n_tracks=spotify_playlist.n_tracks,
        owner_id=spotify_playlist.owner_id,
        generated_by_tastebud=spotify_playlist.generated_by_tastebud or False,
    )


def _is_track_by_artist(track: Track, artist_name: str) -> bool:
    normalized_artist_name = normalize_name(artist_name)
    return any(normalize_name(name) == normalized_artist_name for name in track.artist_names)


class SpotifyMusicProvider:
    def __init__(self, spotify_client: SpotifyClient):
        self.spotify_client = spotify_client

    @classmethod
    def from_user_id(cls, user_id: str) -> "SpotifyMusicProvider":
        return cls(SpotifyClient(user_id=user_id))

    def fetch_playlists(self) -> list[Playlist]:
        return [_get_playlist_from_playlist_dict(item) for item in self.spotify_client.fetch_own_playlists()]

    def fetch_playlist_tracks(self, playlist_id: str) -> list[Track]:
        items = self.spotify_client.fetch_tracks_for_playlist(playlist_id)
        return [track for item in items if (track := _get_track_from_item(item))]

    def fetch_saved_tracks(self) -> list[Track]:
        return [track for item in self.spotify_client.fetch_saved_tracks() if (track := _get_track_from_item(item))]

    def fetch_top_tracks(self, period: TopTracksPeriod) -> list[Track]:
        track_dicts = self.spotify_client.fetch_top_tracks(time_range=TIME_RANGE_PER_PERIOD[period])
        return [_get_track_from_track_dict(track_dict) for track_dict in track_dicts]

    def search_track(self, artist_name: str, track_name: str) -> Track | None:
        track_dicts = self.spotify_client.search_tracks(artist_name=artist_name, track_name=track_name)
        tracks = [_get_track_from_track_dict(track_dict) for track_dict in track_dicts]
        # The search also returns covers and namesakes, so only accept the artist that was asked for
        matching_tracks = [track for track in tracks if _is_track_by_artist(track, artist_name)]
        if not matching_tracks:
            logger.info("No Spotify track found for %s - %s", artist_name, track_name)
            return None
        return matching_tracks[0]

    def create_playlist(self, name: str, description: str) -> Playlist:
        playlist_dict = self.spotify_client.create_playlist(name=name, description=description, public=False)
        return _get_playlist_from_playlist_dict(playlist_dict)

    def replace_playlist_tracks(self, playlist_id: str, track_uris: list[str]) -> None:
        self.spotify_client.replace_tracks_in_playlist(playlist_id, track_uris)

    def add_playlist_tracks(self, playlist_id: str, track_uris: list[str]) -> None:
        self.spotify_client.add_tracks_to_playlist(playlist_id, track_uris)
