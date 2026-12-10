import logging
from typing import ClassVar

from domain.playlists.models import Playlist
from infrastructure.spotify.client import SpotifyClient
from infrastructure.spotify.config import TASTEBUD_PLAYLIST_WATERMARK

logger = logging.getLogger(__name__)


class SpotifyGigPreviewSource:
    MARKET: ClassVar[str] = "NL"  # Top tracks differ per market; the event sources cover the Netherlands
    N_SEARCH_RESULTS: ClassVar[int] = 5

    def __init__(self, user_id: str, client: SpotifyClient | None = None):
        self.user_id = user_id
        self._client = client or SpotifyClient(user_id=user_id)

    def find_top_track_uris_for_artist(self, artist_name: str, n_tracks: int) -> list[str]:
        artist_id = self._find_artist_id(artist_name)
        if artist_id is None:
            logger.warning("Could not find artist %s on Spotify", artist_name)
            return []
        top_tracks = self._client.fetch_artist_top_tracks(artist_id, country=self.MARKET)
        return [track["uri"] for track in top_tracks[:n_tracks]]

    def create_playlist(self, name: str, track_uris: list[str], description: str) -> Playlist:
        # The watermark lets the playlist manager list this playlist under the ones TasteBud made
        full_description = f"{description} {TASTEBUD_PLAYLIST_WATERMARK}"
        playlist_dict = self._client.create_private_playlist_with_tracks(
            user_id=self.user_id, name=name, track_uris=track_uris, description=full_description
        )
        return Playlist(
            id=playlist_dict["id"],
            name=playlist_dict["name"],
            external_url=playlist_dict["external_urls"]["spotify"],
            n_tracks=len(track_uris),
            owner_id=self.user_id,
            generated_by_tastebud=True,
        )

    def _find_artist_id(self, artist_name: str) -> str | None:
        # Only an exact name match counts: a fuzzy hit would put a stranger's songs in the preview
        artists = self._client.search_artists(artist_name, limit=self.N_SEARCH_RESULTS)
        return next((artist["id"] for artist in artists if artist["name"].casefold() == artist_name.casefold()), None)
