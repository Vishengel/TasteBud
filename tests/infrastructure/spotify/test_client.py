import pytest

from domain.exceptions import AccountNotConnectedError
from infrastructure.spotify.client import SpotifyClient


def test_client_for_user_without_token_raises_instead_of_starting_a_browser_login():
    with pytest.raises(AccountNotConnectedError):
        SpotifyClient(user_id="user-who-never-logged-in")
