import pytest
from fastapi.testclient import TestClient

from interface.api.dependencies import get_music_provider
from interface.api.tracklist_import.app import app
from tests.fake_music_provider import FakeMusicProvider, make_track

URL: str = "/api/v1/tracklists/jelle"
GLUE = make_track("spotify:track:glue", name="Glue", artist_names=["Bicep"])


@pytest.fixture
def provider() -> FakeMusicProvider:
    return FakeMusicProvider(search_results={("Bicep", "Glue"): GLUE})


@pytest.fixture
def client(provider: FakeMusicProvider):
    app.dependency_overrides[get_music_provider] = lambda: provider
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_match_returns_found_and_missing_lines(client: TestClient):
    response = client.post(f"{URL}/match", json={"text": "01. Bicep - Glue\nID - ID\njust a note"})

    body = response.json()
    found_uris = [match["track"] and match["track"]["uri"] for match in body["matches"]]
    pytest.assume(found_uris == ["spotify:track:glue", None])
    pytest.assume(body["unparsed_lines"] == ["just a note"])


def test_match_refuses_an_empty_tracklist(client: TestClient):
    assert client.post(f"{URL}/match", json={"text": ""}).status_code == 422


def test_create_playlist_writes_each_track_once(client: TestClient, provider: FakeMusicProvider):
    track = GLUE.model_dump()

    response = client.post(f"{URL}/playlist", json={"name": "Set", "tracks": [track, track]})

    playlist_id = response.json()["playlist"]["id"]
    assert [t.uri for t in provider.playlist_tracks[playlist_id]] == ["spotify:track:glue"]
