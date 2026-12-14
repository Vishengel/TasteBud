from typing import Protocol

from domain.playlists.models import Playlist, TopTracksPeriod, Track
from infrastructure.spotify.exceptions import SPOTIFY_REQUEST_ERRORS
from infrastructure.spotify.music_provider import SpotifyMusicProvider


class MusicProvider(Protocol):
    """The logged-in user's music service. Mirrors MusicProvider of the planned music package, so it can replace it."""

    def fetch_playlists(self) -> list[Playlist]: ...

    def fetch_playlist_tracks(self, playlist_id: str) -> list[Track]: ...

    def fetch_saved_tracks(self) -> list[Track]: ...

    def fetch_top_tracks(self, period: TopTracksPeriod) -> list[Track]: ...

    def search_track(self, artist_name: str, track_name: str) -> Track | None: ...

    def create_playlist(self, name: str, description: str) -> Playlist: ...

    def replace_playlist_tracks(self, playlist_id: str, track_uris: list[str]) -> None: ...

    def add_playlist_tracks(self, playlist_id: str, track_uris: list[str]) -> None: ...


def make_music_provider(user_id: str) -> MusicProvider:
    # Only Spotify for now; the music package's registry takes over here once TasteBud migrates to it
    return SpotifyMusicProvider.from_user_id(user_id)


# What a provider call can raise when the service or the network fails
PROVIDER_REQUEST_ERRORS: tuple[type[Exception], ...] = SPOTIFY_REQUEST_ERRORS
