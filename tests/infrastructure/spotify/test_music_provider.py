import pytest

from domain.playlists.models import TopTracksPeriod
from infrastructure.spotify.client import SpotifyClient
from infrastructure.spotify.music_provider import SpotifyMusicProvider
from infrastructure.spotify.time_range import TimeRange


def _make_track_dict(uri: str, name: str = "Song", artist_names: list[str] | None = None, isrc: str | None = None):
    return {
        "uri": uri,
        "name": name,
        "artists": [{"name": artist_name} for artist_name in artist_names or ["Artist"]],
        "album": {"name": "Album"},
        "external_ids": {"isrc": isrc} if isrc else {},
        "duration_ms": 180000,
    }


class _FakeSpotifyClient(SpotifyClient):
    """Spotify client that never connects and answers from fixed data."""

    def __init__(self, items_to_return: list[dict] | None = None, search_results: list[dict] | None = None):
        self.items_to_return = items_to_return or []
        self.search_results = search_results or []
        self.requests: list[tuple] = []

    def fetch_tracks_for_playlist(self, playlist_id: str) -> list[dict]:
        self.requests.append(("playlist", playlist_id))
        return self.items_to_return

    def fetch_saved_tracks(self) -> list[dict]:
        return self.items_to_return

    def fetch_top_tracks(self, time_range: TimeRange, limit: int = 50) -> list[dict]:
        self.requests.append(("top", time_range, limit))
        return []

    def search_tracks(self, artist_name: str, track_name: str) -> list[dict]:
        self.requests.append(("search", artist_name, track_name))
        return self.search_results


def test_playlist_tracks_read_new_and_old_field_names_and_skip_removed_tracks():
    items = [
        {"item": _make_track_dict("spotify:track:new", isrc="NL1234567890")},
        {"track": _make_track_dict("spotify:track:old")},
        {"item": None},
    ]
    provider = SpotifyMusicProvider(_FakeSpotifyClient(items_to_return=items))

    actual = provider.fetch_playlist_tracks("playlist-id")

    pytest.assume([track.uri for track in actual] == ["spotify:track:new", "spotify:track:old"])
    pytest.assume(actual[0].isrc == "NL1234567890")
    pytest.assume(actual[1].isrc is None)
    pytest.assume(actual[0].artist_names == ["Artist"])


def test_top_tracks_maps_period_to_spotify_time_range():
    client = _FakeSpotifyClient()

    SpotifyMusicProvider(client).fetch_top_tracks(TopTracksPeriod.SHORT)

    assert client.requests == [("top", TimeRange.SHORT, 50)]


def test_search_track_skips_tracks_by_other_artists():
    search_results = [
        _make_track_dict("spotify:track:cover", artist_names=["Cover Band"]),
        _make_track_dict("spotify:track:original", artist_names=["Beyoncé"]),
    ]
    provider = SpotifyMusicProvider(_FakeSpotifyClient(search_results=search_results))

    actual = provider.search_track(artist_name="beyonce", track_name="Halo")

    assert actual is not None and actual.uri == "spotify:track:original"


def test_search_track_without_match_returns_none():
    provider = SpotifyMusicProvider(_FakeSpotifyClient(search_results=[_make_track_dict("spotify:track:x")]))

    assert provider.search_track(artist_name="Nobody", track_name="Nothing") is None
