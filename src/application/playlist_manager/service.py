from application.playlist_manager.playlist_manager import PlaylistManager
from infrastructure.spotify.client import SpotifyClient
from infrastructure.spotify.playlist_management import SpotifyPlaylistManager


def make_playlist_manager(user_id: str) -> PlaylistManager:
    return SpotifyPlaylistManager(SpotifyClient(user_id=user_id), user_id=user_id)
