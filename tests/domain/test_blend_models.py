import pytest

from domain.blend.blend_operations import find_shared_artist_ids, merge_profiles, top_tracks
from domain.blend.models import BlendConfig, ScoredTrack, UserTasteProfile


def _make_track(uri: str, score: float, artist_ids: list[str] | None = None) -> ScoredTrack:
    return ScoredTrack(uri=uri, platform="spotify", score=score, artist_ids=artist_ids or [])


def _make_profile(user_id: str, tracks: list[ScoredTrack], top_artist_ids: list[str]) -> UserTasteProfile:
    return UserTasteProfile(user_id=user_id, platform="spotify", scored_tracks=tracks, top_artist_ids=top_artist_ids)


def test_merge_sums_scores_of_shared_tracks():
    alice = _make_profile("alice", [_make_track("track:a", 1.0), _make_track("track:shared", 0.5)], ["artist:1"])
    bob = _make_profile("bob", [_make_track("track:b", 0.3), _make_track("track:shared", 0.25)], ["artist:2"])

    merged = alice.merge(bob)

    actual = {track.uri: track.score for track in merged.scored_tracks}
    expected = {"track:a": 1.0, "track:shared": 0.75, "track:b": 0.3}
    pytest.assume(actual == expected)
    pytest.assume(merged.user_id == "alice+bob")
    pytest.assume(set(merged.top_artist_ids) == {"artist:1", "artist:2"})


def test_merge_profiles_reduces_over_all_profiles():
    profiles = [_make_profile(name, [_make_track("track:shared", 1.0)], []) for name in ["alice", "bob", "carol"]]

    actual = merge_profiles(profiles).scored_tracks

    assert [(track.uri, track.score) for track in actual] == [("track:shared", 3.0)]


def test_top_tracks_returns_highest_scores_up_to_target_size():
    tracks = [_make_track(f"track:{score}", score) for score in [0.1, 0.9, 0.5, 0.7]]
    profile = _make_profile("alice", tracks, [])

    actual = [track.uri for track in top_tracks(profile, BlendConfig(playlist_name="blend", target_size=2))]

    assert actual == ["track:0.9", "track:0.7"]


def test_find_shared_artist_ids_only_returns_artists_in_multiple_profiles():
    profiles = [
        _make_profile("alice", [], ["artist:1", "artist:2"]),
        _make_profile("bob", [], ["artist:2", "artist:3"]),
        _make_profile("carol", [], ["artist:3"]),
    ]

    actual = sorted(find_shared_artist_ids(profiles))

    assert actual == ["artist:2", "artist:3"]
