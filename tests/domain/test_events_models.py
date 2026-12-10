import pytest
from pydantic import ValidationError

from domain.events.models import Artist, Location, Venue


def test_location_strips_whitespace_and_turns_blank_strings_into_none():
    location = Location(city="  Groningen ", street="   ")

    pytest.assume(location.city == "Groningen")
    pytest.assume(location.street is None)


def test_location_to_address_string_skips_missing_parts():
    location = Location(street="Oosterstraat", street_number="10", postal_code="9711 NN", city="Groningen")

    actual = location.to_address_string()

    assert actual == "Oosterstraat 10, 9711 NN Groningen"


def test_venue_requires_name_or_location():
    with pytest.raises(ValidationError):
        Venue()


def test_artists_are_equal_by_name_regardless_of_playcount():
    pytest.assume(Artist(name="Boris", playcount=10) == Artist(name="Boris"))
    pytest.assume(len({Artist(name="Boris", playcount=10), Artist(name="Boris")}) == 1)
