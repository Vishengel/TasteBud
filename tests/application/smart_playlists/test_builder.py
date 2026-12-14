import pytest

from application.smart_playlists.builder import build_smart_playlist_tracks
from domain.playlists.models import TopTracksPeriod
from domain.smart_playlists.models import SmartPlaylist, SmartPlaylistRules, SourceKind, TrackSource
from tests.fake_music_provider import FakeMusicProvider, make_track


def test_sources_are_merged_in_listed_order_before_rules_apply():
    provider = FakeMusicProvider(
        playlist_tracks={"running": [make_track("spotify:track:a"), make_track("spotify:track:b")]},
        saved_tracks=[make_track("spotify:track:b"), make_track("spotify:track:c")],
        top_tracks={TopTracksPeriod.SHORT: [make_track("spotify:track:d")]},
    )
    smart_playlist = SmartPlaylist(
        user_id="jelle",
        name="Mix",
        sources=[
            TrackSource(kind=SourceKind.TOP_TRACKS, label="Top", period=TopTracksPeriod.SHORT),
            TrackSource(kind=SourceKind.PLAYLIST, label="Running", playlist_id="running"),
            TrackSource(kind=SourceKind.SAVED_TRACKS, label="Liked Songs"),
        ],
        rules=SmartPlaylistRules(deduplicate=True, max_n_tracks=3),
    )

    actual = build_smart_playlist_tracks(smart_playlist, provider)

    assert [track.uri for track in actual] == ["spotify:track:d", "spotify:track:a", "spotify:track:b"]


def test_playlist_source_without_playlist_id_is_rejected():
    with pytest.raises(ValueError):
        TrackSource(kind=SourceKind.PLAYLIST, label="Missing")
