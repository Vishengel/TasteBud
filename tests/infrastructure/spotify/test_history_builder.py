import pytest

from infrastructure.spotify.exceptions import EmptySpotifyResponseError
from infrastructure.spotify.history.spotify_history_builder import SpotifyHistoryBuilder


def test_batch_fetch_asks_for_all_ids_in_one_call_and_skips_unknown_ones():
    calls: list[list[str]] = []

    def fetch_tracks(uris: list[str]) -> dict:
        calls.append(uris)
        return {"tracks": [{"uri": "spotify:track:a"}, None]}

    tracks = SpotifyHistoryBuilder._fetch_batch(fetch_tracks, ["spotify:track:a", "spotify:track:b"], "tracks")

    assert calls == [["spotify:track:a", "spotify:track:b"]]
    assert tracks == [{"uri": "spotify:track:a"}]


def test_batch_fetch_raises_on_an_empty_response():
    with pytest.raises(EmptySpotifyResponseError):
        SpotifyHistoryBuilder._fetch_batch(lambda _uris: None, ["spotify:artist:a"], "artists")
