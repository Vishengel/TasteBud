import pytest

from application.tracklist_import import create_playlist_from_tracks, find_track, match_tracklist
from domain.playlists.tracklist import TracklistEntry
from tests.fake_music_provider import FakeMusicProvider, make_track

GLUE = make_track("spotify:track:glue", name="Glue", artist_names=["Bicep"])


def _make_entry(artist_name: str, track_name: str) -> TracklistEntry:
    return TracklistEntry(line=f"{artist_name} - {track_name}", artist_name=artist_name, track_name=track_name)


def test_find_track_searches_the_line_as_written_first():
    provider = FakeMusicProvider(search_results={("Bicep", "Glue"): GLUE})

    actual = find_track(provider, _make_entry("Bicep", "Glue"))

    pytest.assume(actual == GLUE)
    pytest.assume(provider.searches == [("Bicep", "Glue")])


def test_find_track_falls_back_to_bare_title_and_primary_artist():
    provider = FakeMusicProvider(search_results={("Bicep", "Glue"): GLUE})

    actual = find_track(provider, _make_entry("Bicep & Someone", "Glue (Original Mix)"))

    pytest.assume(actual == GLUE)
    pytest.assume(provider.searches == [("Bicep", "Glue (Original Mix)"), ("Bicep", "Glue")])


def test_find_track_tries_title_artist_order():
    provider = FakeMusicProvider(search_results={("Bicep", "Glue"): GLUE})

    assert find_track(provider, _make_entry("Glue", "Bicep")) == GLUE


def test_find_track_skips_unreleased_tracks_without_searching():
    provider = FakeMusicProvider()

    actual = find_track(provider, _make_entry("ID", "ID"))

    pytest.assume(actual is None)
    pytest.assume(provider.searches == [])


def test_match_tracklist_keeps_order_and_misses():
    provider = FakeMusicProvider(search_results={("Bicep", "Glue"): GLUE})

    actual = match_tracklist(provider, [_make_entry("Nobody", "Nothing"), _make_entry("Bicep", "Glue")])

    assert [match.track for match in actual] == [None, GLUE]


def test_create_playlist_from_tracks_writes_tracks_once_in_order():
    provider = FakeMusicProvider()
    other_track = make_track("spotify:track:other")

    playlist = create_playlist_from_tracks(provider, name="Set", tracks=[GLUE, other_track, GLUE])

    actual = [track.uri for track in provider.playlist_tracks[playlist.id]]
    assert actual == ["spotify:track:glue", "spotify:track:other"]
