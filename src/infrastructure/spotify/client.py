from collections.abc import Callable
from typing import ClassVar

from spotipy import Spotify

from common.util.data_util import chunk_generator
from domain.exceptions import AccountNotConnectedError
from infrastructure.spotify.auth import has_cached_token, make_spotify_oauth
from infrastructure.spotify.exceptions import EmptySpotifyResponseError
from infrastructure.spotify.time_range import TimeRange


def _require_response(response: dict | None, request_description: str) -> dict:
    # spotipy returns None for an empty response body; every endpoint used here should return JSON
    if response is None:
        raise EmptySpotifyResponseError(f"Spotify returned an empty response when {request_description}")
    return response


class SpotifyClient(Spotify):
    GET_ITEM_LIMIT: ClassVar[int] = 50  # Spotify API allows up to 50 items per get request
    PUT_ITEM_LIMIT: ClassVar[int] = 100  # Spotify API allows up to 100 items per put request

    def __init__(self, user_id: str | None = None):
        # A user without a token would make spotipy start an interactive browser login, which hangs a server
        if user_id is not None and not has_cached_token(user_id):
            raise AccountNotConnectedError(user_id)
        super().__init__(auth_manager=make_spotify_oauth(user_id))

    @property
    def current_user_id(self) -> str:
        return self.fetch_current_user()["id"]

    def fetch_current_user(self) -> dict:
        return _require_response(self.current_user(), "fetching the current user")

    def fetch_playlist(self, playlist_id: str) -> dict:
        return _require_response(self.playlist(playlist_id), f"fetching playlist {playlist_id}")

    def create_playlist(self, user_id: str, name: str, description: str, public: bool) -> dict:
        playlist_dict = self.user_playlist_create(user=user_id, name=name, public=public, description=description)
        return _require_response(playlist_dict, f"creating playlist {name} for user {user_id}")

    def fetch_all_playlists(self, user_id: str) -> list[dict]:
        return self._fetch_paginated_items(self.user_playlists, user_id, limit=self.GET_ITEM_LIMIT)

    def fetch_tracks_for_playlist(self, playlist_id: str) -> list[dict]:
        return self._fetch_paginated_items(self.playlist_items, playlist_id, limit=self.GET_ITEM_LIMIT)

    def replace_tracks_in_playlist(self, playlist_id: str, track_uris: list[str]):
        self.playlist_replace_items(playlist_id, [])
        for chunk in chunk_generator(iterable=track_uris, n=self.PUT_ITEM_LIMIT):
            self.playlist_add_items(playlist_id, chunk)

    def fetch_top_tracks(self, time_range: TimeRange, limit: int = 50) -> list[dict]:
        result = self.current_user_top_tracks(limit=limit, time_range=time_range)
        return _require_response(result, f"fetching {time_range} top tracks")["items"]

    def fetch_artist_top_tracks(self, artist_id: str, country: str = "US") -> list[dict]:
        result = self.artist_top_tracks(artist_id, country=country)
        return _require_response(result, f"fetching top tracks of artist {artist_id}")["tracks"]

    def create_private_playlist_with_tracks(
        self, user_id: str, name: str, track_uris: list[str], description: str
    ) -> dict:
        playlist_dict = self.create_playlist(user_id=user_id, name=name, description=description, public=False)
        self.replace_tracks_in_playlist(playlist_dict["id"], track_uris)
        return playlist_dict

    def search_artists(self, artist_name: str, limit: int = 5) -> list[dict]:
        result = self.search(q=f'artist:"{artist_name}"', type="artist", limit=limit)
        return result["artists"]["items"] if result else []

    def _fetch_paginated_items(self, fetch_function: Callable, *args, **kwargs) -> list[dict]:
        items = []
        result = _require_response(fetch_function(*args, **kwargs), f"calling {fetch_function.__name__}")
        items.extend(result["items"])
        while result := self.next(result):
            items.extend(result["items"])
        return items
