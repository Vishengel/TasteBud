import pytest
from fastapi.testclient import TestClient

from domain.playlists.models import Track
from interface.api.dependencies import get_music_provider
from interface.api.playlist_editor.app import app
from tests.fake_music_provider import FakeMusicProvider, make_track

URL: str = "/api/v1/playlists/jelle/mix"


def _dump(tracks: list[Track]) -> list[dict]:
    return [track.model_dump() for track in tracks]


@pytest.fixture
def tracks() -> list[Track]:
    return [
        make_track("spotify:track:b", name="B", artist_names=["Boris"]),
        make_track("spotify:track:a", name="A", artist_names=["Amenra"]),
        make_track("spotify:track:b", name="B", artist_names=["Boris"]),
    ]


@pytest.fixture
def provider(tracks: list[Track]) -> FakeMusicProvider:
    return FakeMusicProvider(playlist_tracks={"mix": list(tracks), "other": []})


@pytest.fixture
def client(provider: FakeMusicProvider):
    app.dependency_overrides[get_music_provider] = lambda: provider
    yield TestClient(app)
    app.dependency_overrides.clear()


def _uris(provider: FakeMusicProvider, playlist_id: str) -> list[str]:
    return [track.uri for track in provider.playlist_tracks[playlist_id]]


def test_get_tracks_returns_the_playlist(client: TestClient):
    actual = [track["uri"] for track in client.get(f"{URL}/tracks").json()["tracks"]]

    assert actual == ["spotify:track:b", "spotify:track:a", "spotify:track:b"]


def test_remove_keeps_the_other_copy_of_a_duplicate(client: TestClient, provider: FakeMusicProvider, tracks):
    response = client.post(f"{URL}/remove", json={"loaded_tracks": _dump(tracks), "positions": [0]})

    pytest.assume(response.json()["n_changed_tracks"] == 1)
    pytest.assume(_uris(provider, "mix") == ["spotify:track:a", "spotify:track:b"])


def test_deduplicate_without_duplicates_writes_nothing(client: TestClient, provider: FakeMusicProvider):
    unique_tracks = [make_track("spotify:track:a"), make_track("spotify:local:x")]
    provider.playlist_tracks["mix"] = list(unique_tracks)

    response = client.post(f"{URL}/deduplicate", json={"loaded_tracks": _dump(unique_tracks)})

    # A playlist with a local file would be refused if this wrote anything
    pytest.assume(response.status_code == 200)
    pytest.assume(response.json()["n_changed_tracks"] == 0)


def test_sort_by_artist_writes_the_new_order(client: TestClient, provider: FakeMusicProvider, tracks):
    response = client.post(f"{URL}/sort", json={"loaded_tracks": _dump(tracks), "sort_key": "artist"})

    pytest.assume(response.status_code == 200)
    pytest.assume(_uris(provider, "mix") == ["spotify:track:a", "spotify:track:b", "spotify:track:b"])


def test_move_removes_from_source_and_adds_to_target(client: TestClient, provider: FakeMusicProvider, tracks):
    body = {"loaded_tracks": _dump(tracks), "positions": [1], "target_playlist_id": "other"}

    response = client.post(f"{URL}/move", json=body)

    pytest.assume(response.status_code == 200)
    pytest.assume(_uris(provider, "mix") == ["spotify:track:b", "spotify:track:b"])
    pytest.assume(_uris(provider, "other") == ["spotify:track:a"])


def test_copy_leaves_out_local_files(client: TestClient, provider: FakeMusicProvider):
    body = {
        "tracks": _dump([make_track("spotify:track:a"), make_track("spotify:local:x")]),
        "target_playlist_id": "other",
    }

    response = client.post(f"{URL}/copy", json=body)

    pytest.assume(response.json()["n_copied_tracks"] == 1)
    pytest.assume(_uris(provider, "other") == ["spotify:track:a"])


def test_edit_of_a_changed_playlist_is_a_conflict(client: TestClient, provider: FakeMusicProvider, tracks):
    stale_tracks = tracks[:2]

    response = client.post(f"{URL}/remove", json={"loaded_tracks": _dump(stale_tracks), "positions": [0]})

    pytest.assume(response.status_code == 409)
    pytest.assume(len(provider.playlist_tracks["mix"]) == 3)


def test_edit_of_a_playlist_with_local_files_is_refused(client: TestClient, provider: FakeMusicProvider):
    tracks_with_local_file = [make_track("spotify:track:a"), make_track("spotify:local:x")]
    provider.playlist_tracks["mix"] = list(tracks_with_local_file)

    response = client.post(f"{URL}/remove", json={"loaded_tracks": _dump(tracks_with_local_file), "positions": [0]})

    assert response.status_code == 422


def test_positions_outside_the_loaded_tracks_are_refused(client: TestClient, provider: FakeMusicProvider, tracks):
    response = client.post(f"{URL}/remove", json={"loaded_tracks": _dump(tracks), "positions": [3]})

    pytest.assume(response.status_code == 422)
    pytest.assume(len(provider.playlist_tracks["mix"]) == 3)
