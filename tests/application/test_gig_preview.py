import datetime

import pytest

from application.event_scanner.gig_preview import create_gig_preview, get_preview_artist_names
from domain.events.models import Artist, Event, Venue
from domain.playlists.models import Playlist


class FakePreviewTrackSource:
    def __init__(self, track_uris_per_artist: dict[str, list[str]]):
        self.track_uris_per_artist = track_uris_per_artist
        self.created_playlists: list[tuple[str, list[str], str]] = []

    def find_top_track_uris_for_artist(self, artist_name: str, n_tracks: int) -> list[str]:
        return self.track_uris_per_artist.get(artist_name, [])[:n_tracks]

    def create_playlist(self, name: str, track_uris: list[str], description: str) -> Playlist:
        self.created_playlists.append((name, track_uris, description))
        return Playlist(id="preview", name=name, external_url="", n_tracks=len(track_uris), owner_id="alice")


def _make_event(artist_names: list[str], day: int) -> Event:
    return Event(
        artists=[Artist(name=name) for name in artist_names],
        date=datetime.date(2026, 12, day),
        venue=Venue(name="Vera"),
    )


def test_preview_artist_names_keep_event_order_and_drop_duplicates_regardless_of_case():
    events = [_make_event(["Boris", "Support"], 12), _make_event(["BORIS", "Sleep"], 13)]

    actual = get_preview_artist_names(events)

    assert actual == ["Boris", "Support", "Sleep"]


def test_preview_artist_names_are_capped():
    events = [_make_event([f"Artist {idx}"], 12) for idx in range(10)]

    assert len(get_preview_artist_names(events, max_artists=3)) == 3


def test_create_gig_preview_adds_top_tracks_and_reports_missing_artists():
    source = FakePreviewTrackSource({"Boris": ["track:1", "track:2", "track:3"], "Sleep": ["track:4"]})
    events = [_make_event(["Boris", "Unknown Local Band"], 14), _make_event(["Sleep"], 12)]

    preview = create_gig_preview(source, events, playlist_name="Gigs", n_tracks_per_artist=2)

    _, track_uris, description = source.created_playlists[0]
    pytest.assume(track_uris == ["track:1", "track:2", "track:4"])
    pytest.assume(preview.found_artist_names == ["Boris", "Sleep"])
    pytest.assume(preview.missing_artist_names == ["Unknown Local Band"])
    pytest.assume("12 December" in description)


def test_create_gig_preview_refuses_to_create_an_empty_playlist():
    source = FakePreviewTrackSource({})

    with pytest.raises(ValueError):
        create_gig_preview(source, [_make_event(["Unknown"], 12)], playlist_name="Gigs")

    assert source.created_playlists == []
