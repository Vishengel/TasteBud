import pytest

from domain.blend.blend_operations import find_shared_artist_ids, get_top_tracks, merge_profiles
from domain.blend.models import BlendResult, Platform, ScoredTrack, UserTasteProfile


def _make_track(uri: str, score: float, contributor_ids: list[str] | None = None) -> ScoredTrack:
    return ScoredTrack(
        uri=uri, platform=Platform.SPOTIFY, score=score, artist_ids=[], contributor_ids=contributor_ids or []
    )


def _make_profile(user_id: str, track_scores: dict[str, float], top_artist_ids: list[str]) -> UserTasteProfile:
    tracks = [_make_track(uri, score, [user_id]) for uri, score in track_scores.items()]
    return UserTasteProfile(
        user_id=user_id, platform=Platform.SPOTIFY, scored_tracks=tracks, top_artist_ids=top_artist_ids
    )


def test_merge_sums_scores_and_contributors_of_shared_tracks():
    alice = _make_profile("alice", {"track:a": 1.0, "track:shared": 0.5}, ["artist:1"])
    bob = _make_profile("bob", {"track:b": 0.3, "track:shared": 0.25}, ["artist:2"])

    merged = alice.merge(bob)

    actual = {track.uri: (track.score, track.contributor_ids) for track in merged.scored_tracks}
    expected = {"track:a": (1.0, ["alice"]), "track:shared": (0.75, ["alice", "bob"]), "track:b": (0.3, ["bob"])}
    pytest.assume(actual == expected)
    pytest.assume(merged.user_id == "alice+bob")
    pytest.assume(merged.top_artist_ids == ["artist:1", "artist:2"])


def test_merge_does_not_change_the_input_profiles():
    alice = _make_profile("alice", {"track:shared": 0.5}, [])
    bob = _make_profile("bob", {"track:shared": 0.25}, [])

    alice.merge(bob)

    pytest.assume(alice.scored_tracks[0].score == 0.5)
    pytest.assume(alice.scored_tracks[0].contributor_ids == ["alice"])


def test_merge_profiles_reduces_over_all_profiles():
    profiles = [_make_profile(name, {"track:shared": 1.0}, []) for name in ["alice", "bob", "carol"]]

    actual = merge_profiles(profiles).scored_tracks

    assert [(track.uri, track.score) for track in actual] == [("track:shared", 3.0)]


def test_get_top_tracks_returns_highest_scores_up_to_n_tracks():
    tracks = [_make_track(f"track:{score}", score) for score in [0.1, 0.9, 0.5, 0.7]]

    actual = [track.uri for track in get_top_tracks(tracks, n_tracks=2)]

    assert actual == ["track:0.9", "track:0.7"]


def test_find_shared_artist_ids_only_returns_artists_in_multiple_profiles():
    profiles = [
        _make_profile("alice", {}, ["artist:1", "artist:2"]),
        _make_profile("bob", {}, ["artist:2", "artist:3"]),
        _make_profile("carol", {}, ["artist:3"]),
    ]

    actual = sorted(find_shared_artist_ids(profiles))

    assert actual == ["artist:2", "artist:3"]


def test_blend_result_counts_shared_expansion_and_per_contributor_tracks():
    blend = BlendResult(
        tracks=[
            _make_track("track:shared", 1.0, ["alice", "bob"]),
            _make_track("track:a", 0.5, ["alice"]),
            _make_track("track:expansion", 0.0, []),
        ],
        n_participants=2,
    )

    pytest.assume([track.uri for track in blend.shared_tracks] == ["track:shared"])
    pytest.assume(blend.n_expansion_tracks == 1)
    pytest.assume(blend.get_n_tracks_per_contributor() == {"alice": 2, "bob": 1})
