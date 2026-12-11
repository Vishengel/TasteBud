import pytest

from infrastructure.spotify.client import SpotifyClient
from infrastructure.spotify.gig_preview_source import SpotifyGigPreviewSource


class FakeSpotifyClient(SpotifyClient):
    """Spotify client that never connects, with fixed artist search results and top tracks."""

    def __init__(self, search_results: dict[str, list[dict]], top_tracks: dict[str, list[dict]]):
        self.search_results = search_results
        self.top_tracks = top_tracks
        self.requested_markets: list[str] = []

    def search_artists(self, artist_name: str, limit: int = 5) -> list[dict]:
        return self.search_results.get(artist_name, [])[:limit]

    def fetch_artist_top_tracks(self, artist_id: str, country: str = "US") -> list[dict]:
        self.requested_markets.append(country)
        return self.top_tracks[artist_id]


def test_only_an_exact_artist_name_match_counts():
    search_results = {"Boris": [{"id": "artist:tribute", "name": "Boris Tribute"}, {"id": "artist:b", "name": "boris"}]}
    top_tracks = {"artist:b": [{"uri": "track:1"}, {"uri": "track:2"}, {"uri": "track:3"}]}
    client = FakeSpotifyClient(search_results, top_tracks)

    actual = SpotifyGigPreviewSource("alice", client=client).find_top_track_uris_for_artist("Boris", n_tracks=2)

    pytest.assume(actual == ["track:1", "track:2"])
    pytest.assume(client.requested_markets == ["NL"])


def test_artist_without_exact_match_has_no_tracks():
    client = FakeSpotifyClient({"Boris": [{"id": "artist:tribute", "name": "Boris Tribute"}]}, top_tracks={})

    actual = SpotifyGigPreviewSource("alice", client=client).find_top_track_uris_for_artist("Boris", n_tracks=2)

    assert actual == []
