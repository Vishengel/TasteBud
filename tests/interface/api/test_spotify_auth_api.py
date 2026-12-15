import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from interface.api.spotify_auth.app import app, callback_router


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def callback_client() -> TestClient:
    root_app = FastAPI()
    root_app.include_router(callback_router)
    return TestClient(root_app, follow_redirects=False)


def test_authorize_url_carries_the_user_id_as_state(client: TestClient):
    url = client.get("/api/v1/authorize-url", params={"user_id": "jelle"}).json()["url"]

    pytest.assume(url.startswith("https://accounts.spotify.com/authorize"))
    pytest.assume("state=jelle" in url)


def test_authorize_url_refuses_a_user_id_with_path_characters(client: TestClient):
    assert client.get("/api/v1/authorize-url", params={"user_id": "../jelle"}).status_code == 422


def test_profile_of_an_unconnected_user_is_not_found(client: TestClient):
    assert client.get("/api/v1/profile/nobody-connected-this").status_code == 404


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("error=access_denied&state=jelle", "/login?error=cancelled"),
        ("state=jelle", "/login?error=auth_failed"),
        ("code=abc&state=..%2Fjelle", "/login?error=auth_failed"),
    ],
)
def test_callback_redirects_failures_to_the_connect_page(callback_client: TestClient, query: str, expected: str):
    response = callback_client.get(f"/auth/spotify/callback?{query}")

    pytest.assume(response.status_code == 307)
    pytest.assume(response.headers["location"] == expected)
