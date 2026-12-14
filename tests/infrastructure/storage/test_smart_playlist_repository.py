from datetime import UTC, datetime
from pathlib import Path

import pytest

from domain.smart_playlists.models import SmartPlaylist, SmartPlaylistRules, SourceKind, TrackSource
from infrastructure.storage.database import Database
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository


@pytest.fixture
def repository(tmp_path: Path) -> SmartPlaylistRepository:
    return SmartPlaylistRepository(Database(path=tmp_path / "tastebud.sqlite3"))


def _make_smart_playlist(user_id: str = "jelle", name: str = "Mix") -> SmartPlaylist:
    return SmartPlaylist(
        user_id=user_id,
        name=name,
        sources=[TrackSource(kind=SourceKind.PLAYLIST, label="Running", playlist_id="running")],
        rules=SmartPlaylistRules(max_n_tracks=100),
    )


def test_saved_smart_playlist_comes_back_with_its_definition(repository: SmartPlaylistRepository):
    saved = repository.save(_make_smart_playlist())

    actual = repository.get(saved.id or 0)

    assert actual == saved


def test_list_for_user_leaves_out_other_users(repository: SmartPlaylistRepository):
    repository.save(_make_smart_playlist(user_id="jelle", name="Mine"))
    repository.save(_make_smart_playlist(user_id="friend", name="Theirs"))

    actual = repository.list_for_user("jelle")

    assert [smart_playlist.name for smart_playlist in actual] == ["Mine"]


def test_failed_sync_keeps_target_and_track_count_of_last_good_sync(repository: SmartPlaylistRepository):
    saved = repository.save(_make_smart_playlist())
    smart_playlist_id = saved.id or 0
    good_sync_time = datetime(2026, 12, 14, 20, 0, tzinfo=UTC)
    failed_sync_time = datetime(2026, 12, 14, 23, 0, tzinfo=UTC)
    repository.record_sync(smart_playlist_id, good_sync_time, target_playlist_id="target", n_tracks=40, error=None)

    repository.record_sync(smart_playlist_id, failed_sync_time, target_playlist_id=None, n_tracks=None, error="boom")

    actual = repository.get(smart_playlist_id)
    pytest.assume(actual.target_playlist_id == "target")
    pytest.assume(actual.n_tracks == 40)
    pytest.assume(actual.last_sync_error == "boom")
    pytest.assume(actual.last_synced_at == failed_sync_time)


def test_updating_keeps_the_sync_state(repository: SmartPlaylistRepository):
    saved = repository.save(_make_smart_playlist())
    smart_playlist_id = saved.id or 0
    repository.record_sync(smart_playlist_id, datetime.now(UTC), target_playlist_id="target", n_tracks=3, error=None)

    repository.save(repository.get(smart_playlist_id).model_copy(update={"name": "Renamed"}))

    actual = repository.get(smart_playlist_id)
    assert (actual.name, actual.target_playlist_id) == ("Renamed", "target")
