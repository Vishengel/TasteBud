import pytest

from infrastructure.podiuminfo.data_model import PodiuminfoInputGenre, PodiuminfoQueryParams


def test_query_params_serialize_genre_as_integer_and_add_page():
    params = PodiuminfoQueryParams(Date_Year=2026, input_genre=PodiuminfoInputGenre.METAL)

    actual = params.to_dict()

    assert actual == {"Date_Year": 2026, "input_genre": 100, "page": 1}


def test_genres_as_strings_are_title_cased():
    actual = PodiuminfoInputGenre.get_genres_as_strings()

    pytest.assume(actual[0] == "Metal")
    pytest.assume(len(actual) == len(PodiuminfoInputGenre))


def test_every_display_genre_maps_back_to_its_enum_member():
    actual = [PodiuminfoInputGenre.from_display_string(genre) for genre in PodiuminfoInputGenre.get_genres_as_strings()]

    assert actual == list(PodiuminfoInputGenre)
