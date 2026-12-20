from fastapi.testclient import TestClient

from main import app


def test_mounted_apis_are_served_next_to_the_ui():
    client = TestClient(app)

    actual = [client.get(path).status_code for path in ["/blend-api/health", "/event-scanner-api/health"]]

    assert actual == [200, 200]


def test_tracklist_api_is_mounted():
    assert TestClient(app).get("/tracklist-import-api/health").status_code == 200
