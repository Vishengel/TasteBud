import pytest

from infrastructure.spotify.config import TASTEBUD_PLAYLIST_WATERMARK
from infrastructure.spotify.models import SpotifyPlaylist, SpotifyTrack


def _make_playlist_dict(description: str) -> dict:
    return {
        "name": "Road trip",
        "href": "https://api.spotify.com/v1/playlists/abc",
        "external_urls": {"spotify": "https://open.spotify.com/playlist/abc"},
        "id": "abc",
        "description": description,
        "tracks": {"href": "https://api.spotify.com/v1/playlists/abc/tracks", "total": 12},
        "collaborative": False,
        "owner": {"id": "alice"},
    }


def test_playlist_from_dict_reads_nested_fields():
    playlist = SpotifyPlaylist.from_spotify_playlist_dict(_make_playlist_dict("Just vibes"))

    pytest.assume(playlist.n_tracks == 12)
    pytest.assume(playlist.owner_id == "alice")
    pytest.assume(playlist.external_url == "https://open.spotify.com/playlist/abc")
    pytest.assume(playlist.generated_by_tastebud is False)


def test_playlist_with_watermark_is_marked_as_generated_by_tastebud():
    description = f"A + B. {TASTEBUD_PLAYLIST_WATERMARK}"

    playlist = SpotifyPlaylist.from_spotify_playlist_dict(_make_playlist_dict(description))

    assert playlist.generated_by_tastebud is True


def test_track_from_dict_reads_uri_from_nested_track():
    actual = SpotifyTrack.from_spotify_track_dict({"track": {"uri": "spotify:track:1"}})

    assert actual.uri == "spotify:track:1"


def test_playlist_from_dict_reads_items_field_since_february_2026():
    playlist_dict = _make_playlist_dict("Just vibes")
    playlist_dict["items"] = {"href": "https://api.spotify.com/v1/playlists/abc/items", "total": 7}
    del playlist_dict["tracks"]

    playlist = SpotifyPlaylist.from_spotify_playlist_dict(playlist_dict)

    pytest.assume(playlist.n_tracks == 7)
    pytest.assume(playlist.tracks_url == "https://api.spotify.com/v1/playlists/abc/items")


def test_track_from_dict_reads_uri_from_nested_item_since_february_2026():
    actual = SpotifyTrack.from_spotify_track_dict({"item": {"uri": "spotify:track:2"}})

    assert actual.uri == "spotify:track:2"
