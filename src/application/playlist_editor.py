import logging

from application.music_provider import MusicProvider
from domain.playlists.models import Track

logger = logging.getLogger(__name__)


class PlaylistChangedError(Exception):
    pass


class PlaylistHasLocalTracksError(Exception):
    pass


class PlaylistEditor:
    """Edits a playlist by writing its whole new track list, after checking nobody changed it in the meantime."""

    def __init__(self, provider: MusicProvider):
        self.provider = provider

    def save(self, playlist_id: str, loaded_tracks: list[Track], new_tracks: list[Track]) -> None:
        current_uris = [track.uri for track in self.provider.fetch_playlist_tracks(playlist_id)]
        if current_uris != [track.uri for track in loaded_tracks]:
            raise PlaylistChangedError(
                f"Playlist {playlist_id} changed in Spotify since it was loaded. Reload it and try again"
            )
        # Rewriting a playlist drops local files, because the API can't add them back
        n_local_tracks = sum(track.is_local for track in loaded_tracks)
        if n_local_tracks:
            raise PlaylistHasLocalTracksError(
                f"Playlist {playlist_id} has {n_local_tracks} local files, which an edit here would remove. "
                "Edit it in the Spotify app instead"
            )
        logger.info("Saving %s tracks to playlist %s (was %s)", len(new_tracks), playlist_id, len(loaded_tracks))
        self.provider.replace_playlist_tracks(playlist_id, [track.uri for track in new_tracks])

    def copy_tracks(self, target_playlist_id: str, tracks: list[Track]) -> None:
        local_free_tracks = [track for track in tracks if not track.is_local]
        self.provider.add_playlist_tracks(target_playlist_id, [track.uri for track in local_free_tracks])

    def move_tracks(
        self,
        playlist_id: str,
        loaded_tracks: list[Track],
        remaining_tracks: list[Track],
        moved_tracks: list[Track],
        target_playlist_id: str,
    ) -> None:
        # Save the source first: if that is refused, nothing was copied either
        self.save(playlist_id, loaded_tracks=loaded_tracks, new_tracks=remaining_tracks)
        self.copy_tracks(target_playlist_id, moved_tracks)
