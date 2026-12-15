import pytest

from domain.playlists.tracklist import (
    TracklistEntry,
    get_bare_track_name,
    get_primary_artist_name,
    parse_tracklist,
)


@pytest.mark.parametrize(
    ("line", "expected_artist_name", "expected_track_name"),
    [
        ("Bicep - Glue", "Bicep", "Glue"),
        ("01. Bicep - Glue", "Bicep", "Glue"),
        ("1) Bicep \u2013 Glue", "Bicep", "Glue"),
        ("#12 Bicep \u2014 Glue", "Bicep", "Glue"),
        ("[00:12:34] Bicep - Glue", "Bicep", "Glue"),
        ("(1:02:03) - Bicep - Glue", "Bicep", "Glue"),
        ("3 - Bicep - Glue", "Bicep", "Glue"),
        ("2 Unlimited - No Limit", "2 Unlimited", "No Limit"),
        ("Jay-Z - 99 Problems", "Jay-Z", "99 Problems"),
        ("Bicep - Glue [Ninja Tune]", "Bicep", "Glue"),
        ("Bicep - Glue (Hammer Remix) [Ninja Tune]", "Bicep", "Glue (Hammer Remix)"),
        ("  Artist - Title - Part 2  ", "Artist", "Title - Part 2"),
    ],
)
def test_parse_tracklist_reads_artist_and_title(line: str, expected_artist_name: str, expected_track_name: str):
    actual = parse_tracklist(line).entries

    assert actual == [
        TracklistEntry(line=line.strip(), artist_name=expected_artist_name, track_name=expected_track_name)
    ]


def test_parse_tracklist_skips_blank_lines_and_returns_unparsed_lines():
    actual = parse_tracklist("Tracklist:\n\nBicep - Glue\n   \nJust some words\n")

    pytest.assume([entry.track_name for entry in actual.entries] == ["Glue"])
    pytest.assume(actual.unparsed_lines == ["Tracklist:", "Just some words"])


@pytest.mark.parametrize(("line", "expected"), [("ID - ID", True), ("Bicep - ID", True), ("Bicep - Glue", False)])
def test_unreleased_tracks_are_recognised(line: str, expected: bool):
    assert parse_tracklist(line).entries[0].is_unreleased is expected


@pytest.mark.parametrize(
    ("artist_name", "expected"),
    [
        ("Fred again.. & Four Tet", "Fred again.."),
        ("Bicep feat. Clara La San", "Bicep"),
        ("Skrillex x Fred again..", "Skrillex"),
        ("Mall Grab, Nia Archives", "Mall Grab"),
        ("Malcolm X", "Malcolm X"),
    ],
)
def test_get_primary_artist_name(artist_name: str, expected: str):
    assert get_primary_artist_name(artist_name) == expected


@pytest.mark.parametrize(
    ("track_name", "expected"),
    [("Glue (Original Mix)", "Glue"), ("Glue feat. Someone", "Glue"), ("Glue [Edit]", "Glue"), ("Glue", "Glue")],
)
def test_get_bare_track_name(track_name: str, expected: str):
    assert get_bare_track_name(track_name) == expected
