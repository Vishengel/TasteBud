from domain.playlists.edits import SortKey, remove_positions, select_positions, sort_tracks
from domain.playlists.models import Track


def _make_track(uri: str, name: str = "", artist: str = "", duration_ms: int | None = None) -> Track:
    return Track(uri=uri, name=name, artist_names=[artist] if artist else [], duration_ms=duration_ms)


def test_remove_positions_keeps_other_copy_of_a_duplicate():
    tracks = [_make_track("spotify:track:a"), _make_track("spotify:track:b"), _make_track("spotify:track:a")]

    actual = remove_positions(tracks, {2})

    assert [track.uri for track in actual] == ["spotify:track:a", "spotify:track:b"]


def test_select_positions_keeps_playlist_order():
    tracks = [_make_track("spotify:track:a"), _make_track("spotify:track:b"), _make_track("spotify:track:c")]

    actual = select_positions(tracks, {2, 0})

    assert [track.uri for track in actual] == ["spotify:track:a", "spotify:track:c"]


def test_sort_by_artist_ignores_case_and_keeps_order_of_ties():
    tracks = [
        _make_track("spotify:track:1", artist="sleep"),
        _make_track("spotify:track:2", artist="Boris"),
        _make_track("spotify:track:3", artist="Sleep"),
    ]

    actual = sort_tracks(tracks, SortKey.ARTIST)

    assert [track.uri for track in actual] == ["spotify:track:2", "spotify:track:1", "spotify:track:3"]


def test_sort_by_duration_descending_puts_unknown_last():
    tracks = [
        _make_track("spotify:track:short", duration_ms=1000),
        _make_track("spotify:track:unknown"),
        _make_track("spotify:track:long", duration_ms=9000),
    ]

    actual = sort_tracks(tracks, SortKey.DURATION, descending=True)

    assert [track.uri for track in actual] == ["spotify:track:long", "spotify:track:short", "spotify:track:unknown"]
