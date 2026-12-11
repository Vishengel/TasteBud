import pytest

from application.blend.blend_engine import BlendEngine, build_blend_description
from domain.blend.models import BlendConfig, Platform, ScoredTrack, UserTasteProfile
from domain.playlists.models import Playlist


class FakeBlendAdapter:
    def __init__(self, profile: UserTasteProfile, artist_top_tracks: dict[str, list[ScoredTrack]] | None = None):
        self.profile = profile
        self.artist_top_tracks = artist_top_tracks or {}
        self.requested_artist_ids: list[str] = []
        self.requested_profiles: list[tuple[str, dict[str, float]]] = []

    def get_taste_profile(self, user_id: str, time_weights: dict[str, float]) -> UserTasteProfile:
        self.requested_profiles.append((user_id, time_weights))
        return self.profile

    def get_artist_top_tracks(self, artist_id: str) -> list[ScoredTrack]:
        self.requested_artist_ids.append(artist_id)
        return self.artist_top_tracks.get(artist_id, [])

    def create_playlist(self, user_id: str, name: str, track_uris: list[str], description: str = "") -> Playlist:
        return Playlist(id=name, name=name, external_url=description, n_tracks=len(track_uris), owner_id=user_id)


def _make_track(uri: str, score: float = 1.0) -> ScoredTrack:
    return ScoredTrack(uri=uri, platform=Platform.SPOTIFY, score=score, artist_ids=[])


def _make_profile(user_id: str, track_scores: dict[str, float], top_artist_ids: list[str]) -> UserTasteProfile:
    tracks = [_make_track(uri, score) for uri, score in track_scores.items()]
    return UserTasteProfile(
        user_id=user_id, platform=Platform.SPOTIFY, scored_tracks=tracks, top_artist_ids=top_artist_ids
    )


def test_create_blend_ranks_tracks_by_combined_score():
    alice = FakeBlendAdapter(_make_profile("alice", {"track:a": 1.0, "track:shared": 0.4}, []))
    bob = FakeBlendAdapter(_make_profile("bob", {"track:b": 0.9, "track:shared": 0.4}, []))
    engine = BlendEngine([alice, bob])

    blend = engine.create_blend(["alice", "bob"], BlendConfig(playlist_name="x", target_size=2))

    actual = [track.uri for track in blend.tracks]

    assert actual == ["track:a", "track:b"]


def test_create_blend_expands_with_shared_artist_tracks_when_short():
    expansion_tracks = {"artist:shared": [_make_track("track:a", 0.0), _make_track("track:expansion", 0.0)]}
    alice = FakeBlendAdapter(
        _make_profile("alice", {"track:a": 1.0}, ["artist:shared", "artist:alice"]), expansion_tracks
    )
    bob = FakeBlendAdapter(_make_profile("bob", {"track:b": 1.0}, ["artist:shared"]))
    engine = BlendEngine([alice, bob])

    blend = engine.create_blend(["alice", "bob"], BlendConfig(playlist_name="x", target_size=3))

    actual = [track.uri for track in blend.tracks]

    pytest.assume(sorted(actual) == ["track:a", "track:b", "track:expansion"])
    pytest.assume(alice.requested_artist_ids == ["artist:shared"])


def test_build_blend_description_mentions_users_and_size():
    actual = build_blend_description(["alice", "bob"], BlendConfig(playlist_name="x", target_size=30))

    pytest.assume("alice + bob" in actual)
    pytest.assume("Target size: 30" in actual)
