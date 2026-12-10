import pytest

from domain.events.models import Artist, Event, Venue
from infrastructure.lastfm.client import LastFMClient
from infrastructure.lastfm.relevancy_score import LastFMRelevancyScore


class FakeLastFMClient(LastFMClient):
    """LastFM client that never connects; the tests load top artists directly so it is never called."""

    def __init__(self):
        pass


def _make_event(artist_names: list[str]) -> Event:
    return Event(artists=[Artist(name=name) for name in artist_names], date="2026-12-12", venue=Venue(name="Vera"))


@pytest.fixture
def loaded_scorer() -> LastFMRelevancyScore:
    """LastFM scorer whose top artists are already loaded: Boris has the highest playcount (200)."""
    top_artists = [Artist(name="Boris", playcount=200), Artist(name="Sunn O)))", playcount=50)]
    scorer = LastFMRelevancyScore(lastfm_client=FakeLastFMClient())
    scorer.username = "alice"
    scorer.top_artists = top_artists
    scorer.top_artists_map = {artist.name: artist for artist in top_artists}
    scorer.artists_loaded = True
    return scorer


def test_score_is_percentage_of_top_artist_playcount(loaded_scorer: LastFMRelevancyScore):
    actual = loaded_scorer.get_score(_make_event(["Sunn O)))", "Unknown Support"]))

    assert actual == 25.0


def test_score_is_zero_without_username(loaded_scorer: LastFMRelevancyScore):
    loaded_scorer.username = None

    assert loaded_scorer.get_score(_make_event(["Boris"])) == 0.0
