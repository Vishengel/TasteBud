import pytest
from fastapi.testclient import TestClient

from application.event_scanner.event_sources.event_source_base import EventSourceType
from interface.api.event_scanner.app import app
from tests.application.test_show_scan import FakeEventSource, make_event


@pytest.fixture
def client():
    original_event_sources = app.state.event_sources
    app.state.event_sources = {EventSourceType.PODIUMINFO: FakeEventSource([make_event("Boris", 22)])}
    yield TestClient(app)
    app.state.event_sources = original_event_sources


def test_scan_returns_scored_shows(client: TestClient):
    body = {"start_date": "2026-12-15", "sources": [{"source": EventSourceType.PODIUMINFO, "genre": "metal"}]}

    shows = client.post("/api/v1/shows/scan", json=body).json()["shows"]

    pytest.assume([show["event"]["artists"][0]["name"] for show in shows] == ["Boris"])
    pytest.assume(shows[0]["hype"] is None)


def test_scan_needs_a_source(client: TestClient):
    assert client.post("/api/v1/shows/scan", json={"start_date": "2026-12-15", "sources": []}).status_code == 422


def test_calendar_is_an_ics_download(client: TestClient):
    event = make_event("Boris", 22).model_dump(mode="json")

    response = client.post("/api/v1/shows/calendar", json={"events": [event]})

    pytest.assume(response.headers["content-type"].startswith("text/calendar"))
    pytest.assume('filename="tastebud-show.ics"' in response.headers["content-disposition"])
    pytest.assume("BEGIN:VCALENDAR" in response.text)


def test_event_source_info_lists_lastfm_periods(client: TestClient):
    info = client.get("/api/v1/events/find").json()

    pytest.assume(len(info["lastfm_periods"]) > 0)
    pytest.assume(info["max_preview_artists"] > 0)


def test_preview_for_an_unconnected_user_is_unauthorized(client: TestClient):
    body = {
        "user_id": "not-connected",
        "events": [make_event("Boris", 22).model_dump(mode="json")],
        "playlist_name": "Preview",
    }

    assert client.post("/api/v1/shows/preview-playlist", json=body).status_code == 401
