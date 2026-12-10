import datetime
from pathlib import Path

import pytest

from infrastructure.podiuminfo.scraping.event_html_parser import extract_events_from_html
from infrastructure.scrape.exceptions import ElementNotFound

FIXTURES_PATH = Path(__file__).parents[2] / "fixtures" / "podiuminfo"


def test_extract_events_parses_ld_json_events():
    page_html = (FIXTURES_PATH / "agenda_page.html").read_text()

    events = extract_events_from_html(page_html)

    boris_event = events[0]
    pytest.assume(len(events) == 2)
    pytest.assume([artist.name for artist in boris_event.artists] == ["Boris", "Support Act"])
    pytest.assume(boris_event.date == datetime.date(2026, 12, 12))
    pytest.assume(boris_event.venue.name == "Vera")
    pytest.assume(boris_event.venue.location.city == "Groningen")
    pytest.assume(boris_event.venue.location.street == "Oosterstraat")
    pytest.assume(boris_event.venue.location.street_number == "44")


def test_extract_events_returns_none_for_events_without_performer():
    page_html = (FIXTURES_PATH / "agenda_page.html").read_text()

    actual = extract_events_from_html(page_html)[1]

    assert actual is None


def test_extract_events_returns_empty_list_for_no_results_page():
    page_html = (FIXTURES_PATH / "no_results_page.html").read_text()

    assert extract_events_from_html(page_html) == []


def test_extract_events_raises_for_unknown_page():
    with pytest.raises(ElementNotFound):
        extract_events_from_html("<html><body>Something else entirely</body></html>")
