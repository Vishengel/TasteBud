import pytest

from domain.exceptions import AccountNotConnectedError
from infrastructure.spotify.client import SpotifyClient


def test_client_for_user_without_token_raises_instead_of_starting_a_browser_login():
    with pytest.raises(AccountNotConnectedError):
        SpotifyClient(user_id="user-who-never-logged-in")


class _OfflineSpotifyClient(SpotifyClient):
    """Spotify client that never connects: answers artist lookups and searches from fixed data."""

    def __init__(self, artist_names: dict[str, str], search_results: list[dict]):
        self.artist_names = artist_names
        self.search_results = search_results
        self.searches: list[dict] = []

    def artist(self, artist_id: str) -> dict:
        return {"id": artist_id, "name": self.artist_names[artist_id]}

    def search(self, q: str, **search_parameters: str | int) -> dict:
        self.searches.append({"q": q, **search_parameters})
        return {"tracks": {"items": self.search_results}}


def _make_track(uri: str, artist_ids: list[str]) -> dict:
    return {"uri": uri, "artists": [{"id": artist_id} for artist_id in artist_ids]}


def test_artist_top_tracks_searches_by_name_within_the_search_limit():
    client = _OfflineSpotifyClient(artist_names={"a1": "Hang Youth"}, search_results=[])

    client.fetch_artist_top_tracks("a1", country="NL")

    assert client.searches == [
        {"q": 'artist:"Hang Youth"', "limit": SpotifyClient.SEARCH_LIMIT, "type": "track", "market": "NL"}
    ]


def test_artist_top_tracks_leaves_out_tracks_by_namesakes():
    search_results = [
        _make_track("spotify:track:own", ["a1"]),
        _make_track("spotify:track:namesake", ["a2"]),
        _make_track("spotify:track:feature", ["a2", "a1"]),
    ]
    client = _OfflineSpotifyClient(artist_names={"a1": "Hang Youth"}, search_results=search_results)

    actual = client.fetch_artist_top_tracks("a1")

    assert [track["uri"] for track in actual] == ["spotify:track:own", "spotify:track:feature"]
