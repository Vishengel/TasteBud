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
    SEARCH_LIMIT: ClassVar[int] = 10  # Spotify API allows up to 10 search results since February 2026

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

    def create_playlist(self, name: str, description: str, public: bool) -> dict:
        # Spotify removed creating a playlist for a given user in February 2026; it is always for the logged-in one
        playlist_dict = self.current_user_playlist_create(name=name, public=public, description=description)
        return _require_response(playlist_dict, f"creating playlist {name}")

    def fetch_own_playlists(self) -> list[dict]:
        # Spotify removed listing another user's playlists in February 2026
        return self._fetch_paginated_items(self.current_user_playlists, limit=self.GET_ITEM_LIMIT)

    def fetch_tracks_for_playlist(self, playlist_id: str) -> list[dict]:
        return self._fetch_paginated_items(self.playlist_items, playlist_id, limit=self.GET_ITEM_LIMIT)

    def replace_tracks_in_playlist(self, playlist_id: str, track_uris: list[str]):
        self.playlist_replace_items(playlist_id, [])
        self.add_tracks_to_playlist(playlist_id, track_uris)

    def add_tracks_to_playlist(self, playlist_id: str, track_uris: list[str]):
        for chunk in chunk_generator(iterable=track_uris, n=self.PUT_ITEM_LIMIT):
            self.playlist_add_items(playlist_id, chunk)

    def fetch_saved_tracks(self) -> list[dict]:
        return self._fetch_paginated_items(self.current_user_saved_tracks, limit=self.GET_ITEM_LIMIT)

    def fetch_top_tracks(self, time_range: TimeRange, limit: int = 50) -> list[dict]:
        result = self.current_user_top_tracks(limit=limit, time_range=time_range)
        return _require_response(result, f"fetching {time_range} top tracks")["items"]

    def fetch_artist_top_tracks(self, artist_id: str, country: str = "US") -> list[dict]:
        # Spotify removed GET /artists/{id}/top-tracks in February 2026; the best matches of a search come closest
        artist = _require_response(self.artist(artist_id), f"fetching artist {artist_id}")
        result = self.search(q=f'artist:"{artist["name"]}"', type="track", limit=self.SEARCH_LIMIT, market=country)
        tracks = _require_response(result, f"searching tracks of artist {artist_id}")["tracks"]["items"]
        # The search also finds namesakes and features, so keep only tracks by this artist
        return [track for track in tracks if any(artist["id"] == artist_id for artist in track["artists"])]

    def create_private_playlist_with_tracks(self, name: str, track_uris: list[str], description: str) -> dict:
        playlist_dict = self.create_playlist(name=name, description=description, public=False)
        self.replace_tracks_in_playlist(playlist_dict["id"], track_uris)
        return playlist_dict

    def search_tracks(self, artist_name: str, track_name: str) -> list[dict]:
        result = self.search(q=f'track:"{track_name}" artist:"{artist_name}"', type="track", limit=self.SEARCH_LIMIT)
        return _require_response(result, f"searching track {artist_name} - {track_name}")["tracks"]["items"]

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
