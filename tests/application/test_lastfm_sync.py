from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pylast import WSError

from application.listening_history.lastfm_sync import LASTFM_SYNC_INTERVAL, sync_due_lastfm_accounts, sync_lastfm_plays
from application.listening_history.spotify_import import import_spotify_export
from domain.listening_history.models import Play, PlaySource
from infrastructure.storage.database import Database
from infrastructure.storage.play_repository import PlayRepository

EXPORT_DIR: Path = Path(__file__).parents[1] / "fixtures" / "spotify_history"
NOW: datetime = datetime(2026, 12, 15, 3, 0, tzinfo=UTC)


@pytest.fixture
def repository(tmp_path: Path) -> PlayRepository:
    return PlayRepository(Database(path=tmp_path / "tastebud.sqlite3"))


def _scrobble(played_at: datetime, track_name: str, artist_name: str = "Sleep") -> Play:
    return Play(
        user_id="jelle",
        played_at=played_at,
        artist_name=artist_name,
        track_name=track_name,
        source=PlaySource.LASTFM,
    )


class FakeLastFM:
    """Serves fixed scrobbles newest first, like LastFM, and remembers what was asked."""

    def __init__(self, scrobbles: list[Play]):
        self.scrobbles = scrobbles
        self.requests: list[tuple[str, datetime | None]] = []

    def fetch_recent_plays(self, lastfm_username: str, user_id: str, since: datetime | None) -> list[Play]:
        self.requests.append((lastfm_username, since))
        newer = [
            play for play in self.scrobbles if play.user_id == user_id and (since is None or play.played_at > since)
        ]
        return sorted(newer, key=lambda play: play.played_at, reverse=True)


def test_scrobbles_matching_the_spotify_export_are_dropped_and_others_kept(repository: PlayRepository):
    import_spotify_export(EXPORT_DIR, "jelle", repository)
    lastfm = FakeLastFM(
        [
            _scrobble(datetime(2025, 3, 1, 20, 0, 5, tzinfo=UTC), "Dopesmoker"),  # Scrobble of the export's play
            _scrobble(datetime(2025, 3, 1, 21, 0, tzinfo=UTC), "Holy Mountain"),  # Vinyl, same evening
            _scrobble(datetime(2026, 6, 1, tzinfo=UTC), "Dopesmoker"),  # After the export
        ]
    )

    sync_lastfm_plays("jelle", "jelle-fm", lastfm.fetch_recent_plays, repository)

    actual = [(play.source, play.track_name) for play in repository.get_plays("jelle")]
    assert actual == [
        (PlaySource.SPOTIFY_EXPORT, "Dopesmoker"),
        (PlaySource.SPOTIFY_EXPORT, "Akuma No Kuma"),
        (PlaySource.LASTFM, "Holy Mountain"),
        (PlaySource.LASTFM, "Dopesmoker"),
    ]


def test_next_sync_only_asks_for_scrobbles_after_the_newest_stored_one(repository: PlayRepository):
    newest = datetime(2026, 12, 1, tzinfo=UTC)
    lastfm = FakeLastFM([_scrobble(newest - timedelta(days=1), "A"), _scrobble(newest, "B")])
    sync_lastfm_plays("jelle", "jelle-fm", lastfm.fetch_recent_plays, repository)

    n_new_plays = sync_lastfm_plays("jelle", "jelle-fm", lastfm.fetch_recent_plays, repository)

    pytest.assume(lastfm.requests == [("jelle-fm", None), ("jelle-fm", newest)])
    pytest.assume(n_new_plays == 0)


def test_spotify_import_after_lastfm_removes_the_scrobbles_it_covers(repository: PlayRepository):
    lastfm = FakeLastFM([_scrobble(datetime(2025, 3, 1, 20, 1, tzinfo=UTC), "Dopesmoker")])
    sync_lastfm_plays("jelle", "jelle-fm", lastfm.fetch_recent_plays, repository)

    import_spotify_export(EXPORT_DIR, "jelle", repository)

    assert repository.count_plays("jelle") == {PlaySource.SPOTIFY_EXPORT: 2}


def test_due_accounts_sync_and_a_failing_one_is_retried_next_time(repository: PlayRepository):
    repository.link_lastfm_account("jelle", "jelle-fm")
    repository.link_lastfm_account("friend", "friend-fm")
    repository.link_lastfm_account("recent", "recent-fm")
    repository.record_lastfm_sync("recent", NOW - LASTFM_SYNC_INTERVAL / 2)
    lastfm = FakeLastFM([_scrobble(datetime(2026, 12, 1, tzinfo=UTC), "A")])

    def fetch_recent_plays(lastfm_username: str, user_id: str, since: datetime | None) -> list[Play]:
        if lastfm_username == "friend-fm":
            raise WSError(network=None, status="29", details="Rate limit exceeded")
        return lastfm.fetch_recent_plays(lastfm_username, user_id, since)

    sync_due_lastfm_accounts(repository, fetch_recent_plays, now=NOW)

    synced_at = {account.user_id: account.last_synced_at for account in repository.list_lastfm_accounts()}
    pytest.assume(synced_at == {"jelle": NOW, "friend": None, "recent": NOW - LASTFM_SYNC_INTERVAL / 2})
    pytest.assume([username for username, _ in lastfm.requests] == ["jelle-fm"])
