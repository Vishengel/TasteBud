from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from domain.listening_history.models import Play, PlaySource
from infrastructure.storage.database import Database
from infrastructure.storage.play_repository import PlayRepository


@pytest.fixture
def repository(tmp_path: Path) -> PlayRepository:
    return PlayRepository(Database(path=tmp_path / "tastebud.sqlite3"))


def _make_play(played_at: datetime, source: PlaySource = PlaySource.LASTFM, track_name: str = "Song") -> Play:
    return Play(user_id="jelle", played_at=played_at, artist_name="Artist", track_name=track_name, source=source)


def test_adding_the_same_plays_twice_stores_them_once(repository: PlayRepository):
    plays = [_make_play(datetime(2025, 1, 1, 12, tzinfo=UTC)), _make_play(datetime(2025, 1, 1, 12, 4, tzinfo=UTC))]

    n_first = repository.add_plays(plays)
    n_second = repository.add_plays(plays)

    assert (n_first, n_second) == (2, 0)


def test_plays_come_back_in_utc_and_time_order(repository: PlayRepository):
    amsterdam = timezone(timedelta(hours=1))
    repository.add_plays(
        [
            _make_play(datetime(2025, 1, 1, 14, 0, tzinfo=amsterdam), track_name="Later"),
            _make_play(datetime(2025, 1, 1, 12, 30, tzinfo=UTC), track_name="Earlier"),
        ]
    )

    actual = repository.get_plays("jelle")

    pytest.assume([play.track_name for play in actual] == ["Earlier", "Later"])
    pytest.assume(actual[1].played_at == datetime(2025, 1, 1, 13, 0, tzinfo=UTC))


def test_period_spans_first_to_last_play_of_one_source(repository: PlayRepository):
    first = datetime(2024, 5, 1, tzinfo=UTC)
    last = datetime(2025, 5, 1, tzinfo=UTC)
    repository.add_plays(
        [
            _make_play(first, source=PlaySource.SPOTIFY_EXPORT),
            _make_play(last, source=PlaySource.SPOTIFY_EXPORT),
            _make_play(datetime(2026, 1, 1, tzinfo=UTC), source=PlaySource.LASTFM),
        ]
    )

    pytest.assume(repository.get_period("jelle", PlaySource.SPOTIFY_EXPORT) == (first, last))
    pytest.assume(repository.get_period("someone-else", PlaySource.SPOTIFY_EXPORT) is None)
