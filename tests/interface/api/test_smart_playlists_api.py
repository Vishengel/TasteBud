from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from application.storage import make_play_repository, make_smart_playlist_repository
from domain.listening_history.models import Play, PlaySource
from domain.smart_playlists.models import SourceKind
from infrastructure.storage.database import Database
from infrastructure.storage.play_repository import PlayRepository
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository
from interface.api.dependencies import get_music_provider
from interface.api.smart_playlists.app import app
from tests.fake_music_provider import FakeMusicProvider, make_track

RUNNING_SOURCE: dict = {"kind": "playlist", "label": "Running", "playlist_id": "running"}


@pytest.fixture
def provider() -> FakeMusicProvider:
    return FakeMusicProvider(
        playlist_tracks={"running": [make_track("spotify:track:a"), make_track("spotify:track:b")]}
    )


@pytest.fixture
def database(tmp_path: Path) -> Database:
    return Database(path=tmp_path / "tastebud.sqlite3")


@pytest.fixture
def client(provider: FakeMusicProvider, database: Database):
    app.dependency_overrides[get_music_provider] = lambda: provider
    app.dependency_overrides[make_smart_playlist_repository] = lambda: SmartPlaylistRepository(database)
    app.dependency_overrides[make_play_repository] = lambda: PlayRepository(database)
    yield TestClient(app)
    app.dependency_overrides.clear()


def _create(client: TestClient, user_id: str = "jelle", name: str = "Mix") -> dict:
    response = client.post(f"/api/v1/smart-playlists/{user_id}", json={"name": name, "sources": [RUNNING_SOURCE]})
    assert response.status_code == 201
    return response.json()


def test_created_smart_playlist_is_listed_for_its_user_only(client: TestClient):
    created = _create(client)

    actual = client.get("/api/v1/smart-playlists/jelle").json()["smart_playlists"]

    pytest.assume([smart_playlist["id"] for smart_playlist in actual] == [created["id"]])
    pytest.assume(client.get("/api/v1/smart-playlists/someone-else").json()["smart_playlists"] == [])


def test_update_changes_name_and_rules(client: TestClient):
    created = _create(client)

    response = client.put(
        f"/api/v1/smart-playlists/jelle/{created['id']}",
        json={"name": "Short mix", "sources": [RUNNING_SOURCE], "rules": {"deduplicate": True, "max_n_tracks": 1}},
    )

    pytest.assume(response.status_code == 200)
    pytest.assume(response.json()["name"] == "Short mix")
    pytest.assume(response.json()["rules"]["max_n_tracks"] == 1)


def test_another_users_smart_playlist_is_not_found(client: TestClient):
    created = _create(client)

    pytest.assume(client.delete(f"/api/v1/smart-playlists/someone-else/{created['id']}").status_code == 404)
    pytest.assume(client.post(f"/api/v1/smart-playlists/someone-else/{created['id']}/sync").status_code == 404)
    pytest.assume(len(client.get("/api/v1/smart-playlists/jelle").json()["smart_playlists"]) == 1)


def test_delete_removes_the_smart_playlist(client: TestClient):
    created = _create(client)

    response = client.delete(f"/api/v1/smart-playlists/jelle/{created['id']}")

    pytest.assume(response.status_code == 204)
    pytest.assume(client.get("/api/v1/smart-playlists/jelle").json()["smart_playlists"] == [])


def test_sync_now_fills_the_target_playlist(client: TestClient, provider: FakeMusicProvider):
    created = _create(client)

    response = client.post(f"/api/v1/smart-playlists/jelle/{created['id']}/sync")

    synced = response.json()
    pytest.assume(response.status_code == 200)
    pytest.assume(synced["n_tracks"] == 2)
    actual = [track.uri for track in provider.playlist_tracks[synced["target_playlist_id"]]]
    pytest.assume(actual == ["spotify:track:a", "spotify:track:b"])


def test_history_sources_are_offered_only_with_plays(client: TestClient, database: Database):
    def get_kinds() -> set[str]:
        return {source["kind"] for source in client.get("/api/v1/smart-playlists/jelle/sources").json()["sources"]}

    pytest.assume(SourceKind.FORGOTTEN_FAVOURITES not in get_kinds())
    pytest.assume(SourceKind.PLAYLIST in get_kinds())

    play = Play(
        user_id="jelle",
        played_at=datetime(2026, 12, 1, tzinfo=UTC),
        artist_name="Boris",
        track_name="Farewell",
        source=PlaySource.LASTFM,
    )
    PlayRepository(database).add_plays([play])

    pytest.assume(SourceKind.FORGOTTEN_FAVOURITES in get_kinds())
