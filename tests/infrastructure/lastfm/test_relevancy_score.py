import asyncio

import pytest

from domain.events.models import Artist, Event, Venue
from infrastructure.lastfm.client import LastFMClient, Period
from infrastructure.lastfm.relevancy_score import LastFMPeriodOption, LastFMRelevancyScore, build_similar_artist_map


class FakeLastFMClient(LastFMClient):
    """LastFM client that never connects and returns fixed top artists for every user and period."""

    def __init__(self, top_artists: list[Artist], similar_artists: dict[str, list[str]] | None = None):
        self.top_artists = top_artists
        self.similar_artists = similar_artists or {}
        self.requests: list[tuple[str | None, Period, int | None]] = []

    def get_top_artists_for_user(
        self, username: str | None, period: Period = Period.OVERALL, limit: int | None = None
    ) -> list[Artist]:
        self.requests.append((username, period, limit))
        return self.top_artists

    def get_similar_artists(self, artist_name: str, limit: int | None = 10) -> list[str]:
        return self.similar_artists.get(artist_name, [])[:limit]


def _make_event(artist_names: list[str]) -> Event:
    return Event(artists=[Artist(name=name) for name in artist_names], date="2026-12-12", venue=Venue(name="Vera"))


async def _load_top_artists(scorer: LastFMRelevancyScore) -> None:
    scorer.prepare_top_artists()
    if scorer._load_top_artists_task is not None:
        await scorer._load_top_artists_task


@pytest.fixture
def lastfm_client() -> FakeLastFMClient:
    """Boris has the highest playcount (200), so every score is a percentage of 200."""
    return FakeLastFMClient(
        top_artists=[Artist(name="Boris", playcount=200), Artist(name="Sunn O)))", playcount=50)],
        similar_artists={"Boris": ["Earth", "Sunn O)))"], "Sunn O)))": ["Earth", "Khanate"]},
    )


@pytest.fixture
def loaded_scorer(lastfm_client: FakeLastFMClient) -> LastFMRelevancyScore:
    scorer = LastFMRelevancyScore(lastfm_client=lastfm_client)
    scorer.active = True
    scorer.username = "alice"
    asyncio.run(_load_top_artists(scorer))
    return scorer


def test_score_is_percentage_of_top_artist_playcount(loaded_scorer: LastFMRelevancyScore):
    actual = loaded_scorer.get_score(_make_event(["Sunn O)))", "Unknown Support"]))

    assert actual == 25.0


def test_score_matches_artist_names_case_insensitively(loaded_scorer: LastFMRelevancyScore):
    actual = loaded_scorer.get_score(_make_event(["BORIS"]))

    assert actual == 100.0


def test_score_is_zero_without_username(loaded_scorer: LastFMRelevancyScore):
    loaded_scorer.username = None

    assert loaded_scorer.get_score(_make_event(["Boris"])) == 0.0


def test_changing_username_or_period_triggers_a_reload(
    loaded_scorer: LastFMRelevancyScore, lastfm_client: FakeLastFMClient
):
    loaded_scorer.username = "bob"
    pytest.assume(not loaded_scorer.artists_loaded)
    asyncio.run(_load_top_artists(loaded_scorer))

    async def change_period():
        loaded_scorer.set_period(LastFMPeriodOption.SEVEN_DAYS)
        await _load_top_artists(loaded_scorer)

    asyncio.run(change_period())

    actual = [(username, period) for username, period, _ in lastfm_client.requests]
    expected = [("alice", Period.TWELVEMONTHS), ("bob", Period.TWELVEMONTHS), ("bob", Period.SEVENDAYS)]
    pytest.assume(actual == expected)
    pytest.assume(loaded_scorer.artists_loaded)


def test_unchanged_username_and_period_do_not_reload(
    loaded_scorer: LastFMRelevancyScore, lastfm_client: FakeLastFMClient
):
    asyncio.run(_load_top_artists(loaded_scorer))

    assert len(lastfm_client.requests) == 1


def test_similar_artist_map_skips_top_artists_and_keeps_play_order():
    similar_artists = {"Boris": ["Earth", "Sunn O)))"], "Sunn O)))": ["earth", "Khanate"]}

    actual = build_similar_artist_map(["Boris", "Sunn O)))"], lambda name: similar_artists.get(name, []))

    assert actual == {"earth": ["Boris", "Sunn O)))"], "khanate": ["Sunn O)))"]}


def test_event_by_similar_artist_names_the_top_artists_it_resembles(loaded_scorer: LastFMRelevancyScore):
    actual = loaded_scorer.get_similar_top_artist_names(_make_event(["EARTH", "Khanate"]))

    assert actual == ["Boris", "Sunn O)))"]


def test_event_by_a_top_artist_is_not_also_a_discovery(loaded_scorer: LastFMRelevancyScore):
    assert loaded_scorer.get_similar_top_artist_names(_make_event(["Sunn O)))"])) == []


def test_load_top_artists_loads_once_per_username_and_period(lastfm_client: FakeLastFMClient):
    scorer = LastFMRelevancyScore(lastfm_client=lastfm_client)
    scorer.username = "alice"

    asyncio.run(scorer.load_top_artists())
    asyncio.run(scorer.load_top_artists())

    pytest.assume(scorer.artists_loaded)
    pytest.assume(len(lastfm_client.requests) == 1)
