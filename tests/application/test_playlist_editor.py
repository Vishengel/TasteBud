import pytest

from application.playlist_editor import PlaylistChangedError, PlaylistEditor, PlaylistHasLocalTracksError
from tests.fake_music_provider import FakeMusicProvider, make_track


def _uris(provider: FakeMusicProvider, playlist_id: str) -> list[str]:
    return [track.uri for track in provider.playlist_tracks[playlist_id]]


def test_save_writes_new_track_list():
    provider = FakeMusicProvider(
        playlist_tracks={"mix": [make_track("spotify:track:a"), make_track("spotify:track:b")]}
    )
    loaded_tracks = provider.fetch_playlist_tracks("mix")

    PlaylistEditor(provider).save("mix", loaded_tracks=loaded_tracks, new_tracks=loaded_tracks[::-1])

    assert _uris(provider, "mix") == ["spotify:track:b", "spotify:track:a"]


def test_save_refuses_when_playlist_changed_since_loading():
    provider = FakeMusicProvider(playlist_tracks={"mix": [make_track("spotify:track:a")]})
    loaded_tracks = provider.fetch_playlist_tracks("mix")
    provider.add_playlist_tracks("mix", ["spotify:track:added-on-phone"])

    with pytest.raises(PlaylistChangedError):
        PlaylistEditor(provider).save("mix", loaded_tracks=loaded_tracks, new_tracks=[])

    assert _uris(provider, "mix") == ["spotify:track:a", "spotify:track:added-on-phone"]


def test_save_refuses_playlist_with_local_files():
    provider = FakeMusicProvider(playlist_tracks={"mix": [make_track("spotify:local:Artist:Album:Song:180")]})
    loaded_tracks = provider.fetch_playlist_tracks("mix")

    with pytest.raises(PlaylistHasLocalTracksError):
        PlaylistEditor(provider).save("mix", loaded_tracks=loaded_tracks, new_tracks=[])


def test_move_removes_from_source_and_appends_to_target():
    provider = FakeMusicProvider(
        playlist_tracks={
            "inbox": [make_track("spotify:track:a"), make_track("spotify:track:b")],
            "doom": [make_track("spotify:track:x")],
        }
    )
    loaded_tracks = provider.fetch_playlist_tracks("inbox")

    PlaylistEditor(provider).move_tracks(
        "inbox",
        loaded_tracks=loaded_tracks,
        remaining_tracks=loaded_tracks[:1],
        moved_tracks=loaded_tracks[1:],
        target_playlist_id="doom",
    )

    pytest.assume(_uris(provider, "inbox") == ["spotify:track:a"])
    pytest.assume(_uris(provider, "doom") == ["spotify:track:x", "spotify:track:b"])


def test_refused_move_copies_nothing():
    provider = FakeMusicProvider(playlist_tracks={"inbox": [make_track("spotify:track:a")], "doom": []})
    loaded_tracks = provider.fetch_playlist_tracks("inbox")
    provider.add_playlist_tracks("inbox", ["spotify:track:new"])

    with pytest.raises(PlaylistChangedError):
        PlaylistEditor(provider).move_tracks(
            "inbox",
            loaded_tracks=loaded_tracks,
            remaining_tracks=[],
            moved_tracks=loaded_tracks,
            target_playlist_id="doom",
        )

    assert _uris(provider, "doom") == []
