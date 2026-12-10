import pytest

from infrastructure.spotify.blend_adapter import SpotifyAdapter
from infrastructure.spotify.client import SpotifyClient
from infrastructure.spotify.time_range import TimeRange


def _make_track_dict(uri: str, artist_id: str) -> dict:
    return {"uri": uri, "name": uri.upper(), "artists": [{"id": artist_id, "name": artist_id.upper()}]}


class FakeSpotifyClient(SpotifyClient):
    """Spotify client that never connects and serves fixed top tracks per time range."""

    def __init__(self, top_tracks_per_range: dict[TimeRange, list[dict]]):
        self.top_tracks_per_range = top_tracks_per_range

    def fetch_top_tracks(self, time_range: TimeRange, limit: int = 50) -> list[dict]:
        return self.top_tracks_per_range[time_range][:limit]


def test_taste_profile_scores_tracks_by_weighted_reciprocal_rank():
    client = FakeSpotifyClient(
        {
            TimeRange.LONG: [_make_track_dict("track:a", "artist:1"), _make_track_dict("track:b", "artist:2")],
            TimeRange.SHORT: [_make_track_dict("track:b", "artist:2")],
        }
    )
    adapter = SpotifyAdapter("alice", client=client)

    profile = adapter.get_taste_profile("alice", {"long": 0.5, "short": 0.2})

    actual = {track.uri: round(track.score, 3) for track in profile.scored_tracks}
    pytest.assume(actual == {"track:a": 0.5, "track:b": 0.45})  # track:b: 0.5 / 2 + 0.2 / 1
    pytest.assume(profile.top_artist_ids == ["artist:1", "artist:2"])
    pytest.assume(profile.scored_tracks[0].name == "TRACK:A")
    pytest.assume(profile.scored_tracks[0].contributor_ids == ["alice"])
