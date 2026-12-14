from datetime import UTC, datetime
from pathlib import Path

import pytest

from application.listening_history.spotify_import import import_spotify_export
from infrastructure.storage.database import Database
from infrastructure.storage.play_repository import PlayRepository

EXPORT_DIR: Path = Path(__file__).parents[1] / "fixtures" / "spotify_history"


@pytest.fixture
def repository(tmp_path: Path) -> PlayRepository:
    return PlayRepository(Database(path=tmp_path / "tastebud.sqlite3"))


def test_import_stores_track_plays_with_their_start_time_and_skips_podcasts(repository: PlayRepository):
    n_new_plays = import_spotify_export(EXPORT_DIR, "jelle", repository)

    actual = repository.get_plays("jelle")
    pytest.assume(n_new_plays == 2)
    pytest.assume([play.track_name for play in actual] == ["Dopesmoker", "Akuma No Kuma"])
    # The export stamps a play when it ended; 210 seconds before 20:03:30 is when it started
    pytest.assume(actual[0].played_at == datetime(2025, 3, 1, 20, 0, tzinfo=UTC))
    pytest.assume((actual[1].skipped, actual[1].ms_played) == (True, 5000))


def test_importing_again_adds_nothing(repository: PlayRepository):
    import_spotify_export(EXPORT_DIR, "jelle", repository)

    assert import_spotify_export(EXPORT_DIR, "jelle", repository) == 0


def test_folder_without_history_files_explains_what_is_missing(tmp_path: Path, repository: PlayRepository):
    with pytest.raises(FileNotFoundError, match="extended streaming history"):
        import_spotify_export(tmp_path, "jelle", repository)
