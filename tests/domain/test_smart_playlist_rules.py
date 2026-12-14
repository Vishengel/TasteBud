import pytest

from domain.smart_playlists.models import SmartPlaylistRules
from domain.smart_playlists.rules import apply_rules
from tests.fake_music_provider import make_track


def test_deduplicate_keeps_first_of_same_uri_or_same_isrc():
    tracks = [
        make_track("spotify:track:album", isrc="nl1"),
        make_track("spotify:track:other"),
        make_track("spotify:track:single", isrc="NL1"),
        make_track("spotify:track:other"),
    ]

    actual = apply_rules(tracks, SmartPlaylistRules(deduplicate=True))

    assert [track.uri for track in actual] == ["spotify:track:album", "spotify:track:other"]


def test_without_deduplicate_duplicates_stay():
    tracks = [make_track("spotify:track:a"), make_track("spotify:track:a")]

    actual = apply_rules(tracks, SmartPlaylistRules(deduplicate=False))

    assert len(actual) == 2


def test_max_length_cuts_after_deduplicating():
    tracks = [make_track("spotify:track:a"), make_track("spotify:track:a"), make_track("spotify:track:b")]

    actual = apply_rules(tracks, SmartPlaylistRules(deduplicate=True, max_n_tracks=2))

    assert [track.uri for track in actual] == ["spotify:track:a", "spotify:track:b"]


def test_local_files_are_always_left_out():
    tracks = [make_track("spotify:local:Artist:Album:Song:180"), make_track("spotify:track:a")]

    actual = apply_rules(tracks, SmartPlaylistRules(deduplicate=False))

    assert [track.uri for track in actual] == ["spotify:track:a"]


def test_max_length_must_be_positive():
    with pytest.raises(ValueError):
        SmartPlaylistRules(max_n_tracks=0)
