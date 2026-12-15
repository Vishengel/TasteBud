import logging
import re
from dataclasses import dataclass
from enum import StrEnum

from spotipy import Spotify, SpotifyException, SpotifyOauthError

from common.config import BaseConfig
from infrastructure.spotify.auth import get_credentials_cache_path, has_cached_token, make_spotify_oauth
from infrastructure.spotify.client import SpotifyClient

logger = logging.getLogger(__name__)

SAFE_USER_ID_PATTERN: str = r"^[\w-]+$"  # The user id names a token file, so no path characters
_SAFE_USER_ID = re.compile(SAFE_USER_ID_PATTERN)


class ConnectResult(StrEnum):
    CONNECTED = "connected"
    AUTH_FAILED = "auth_failed"
    WRONG_ACCOUNT = "wrong_account"


class TokenOwnerMismatchError(Exception):
    pass


@dataclass
class SpotifyProfile:
    user_id: str
    display_name: str


def is_safe_user_id(user_id: str) -> bool:
    return bool(_SAFE_USER_ID.match(user_id))


def get_authorize_url(user_id: str) -> str:
    # The user id travels as OAuth state, so the callback knows whose token it receives
    return make_spotify_oauth(user_id, state=user_id).get_authorize_url()


def fetch_profile_if_connected(user_id: str) -> SpotifyProfile | None:
    """
    Fetch the Spotify profile of a user who connected their account.

    :return: None if the user id is unsafe or the user has no usable token.
    :raises TokenOwnerMismatchError: If the stored token belongs to another Spotify account.
    """
    if not is_safe_user_id(user_id) or not has_cached_token(user_id):
        return None
    profile = SpotifyClient(user_id=user_id).fetch_current_user()
    if profile["id"] != user_id:
        raise TokenOwnerMismatchError(f"The Spotify token of {user_id} belongs to {profile['id']}")
    return SpotifyProfile(user_id=user_id, display_name=profile.get("display_name") or user_id)


def connect_account(user_id: str, code: str) -> ConnectResult:
    """Exchange the code from Spotify's callback for a token, and keep it only if it is for this user id."""
    if not is_safe_user_id(user_id):
        logger.warning("Rejected unsafe user id %r", user_id)
        return ConnectResult.AUTH_FAILED

    BaseConfig.ensure_dirs()
    try:
        token = make_spotify_oauth(user_id).get_access_token(code, as_dict=False)
        profile = Spotify(auth=token).me() if token else None
    except (SpotifyException, SpotifyOauthError):
        logger.exception("Spotify OAuth error for user_id=%s", user_id)
        return ConnectResult.AUTH_FAILED

    if not profile:
        logger.error("Token exchange returned no token for user_id=%s", user_id)
        return ConnectResult.AUTH_FAILED

    # Someone logged in to Spotify with another account than the user id they entered
    if profile["id"] != user_id:
        logger.warning("User id %s authorized Spotify account %s instead", user_id, profile["id"])
        get_credentials_cache_path(user_id).unlink(missing_ok=True)
        return ConnectResult.WRONG_ACCOUNT
    return ConnectResult.CONNECTED
