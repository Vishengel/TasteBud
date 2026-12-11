import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from spotipy import SpotifyException

from domain.exceptions import AccountNotConnectedError
from interface.api.app_factory import create_app

router = APIRouter()


@router.get("/not-connected")
async def raise_not_connected():
    raise AccountNotConnectedError("alice")


@router.get("/spotify-error")
async def raise_spotify_error():
    raise SpotifyException(http_status=404, code=-1, msg="Playlist not found")


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app("Test Service", [router]))


def test_app_has_health_route(client: TestClient):
    assert client.get("/health").status_code == 200


def test_account_not_connected_maps_to_unauthorized(client: TestClient):
    response = client.get("/not-connected")

    pytest.assume(response.status_code == 401)
    pytest.assume("alice" in response.json()["reason"])


def test_spotify_error_keeps_spotify_http_status(client: TestClient):
    response = client.get("/spotify-error")

    pytest.assume(response.status_code == 404)
    pytest.assume(response.json()["reason"] == "Playlist not found")
