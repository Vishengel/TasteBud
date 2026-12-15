import pytest
from fastapi.testclient import TestClient

from interface.api.blend.app import app


def test_all_unconnected_participants_are_named_in_one_error():
    body = {
        "initiator": {"user_id": "not-connected-1"},
        "participants": [{"user_id": "not-connected-2"}],
        "config": {"playlist_name": "Blend"},
    }

    response = TestClient(app).post("/api/v1/blend", json=body)

    pytest.assume(response.status_code == 401)
    pytest.assume("not-connected-1" in response.json()["detail"])
    pytest.assume("not-connected-2" in response.json()["detail"])
