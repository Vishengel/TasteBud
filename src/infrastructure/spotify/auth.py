import json
import logging
from pathlib import Path

from spotipy import CacheFileHandler, SpotifyOAuth

from infrastructure.spotify.config import CONFIG

logger = logging.getLogger(__name__)

SCOPE: list[str] = [
    "user-library-read",
    "user-library-modify",
    "playlist-modify-public",
    "playlist-modify-private",
    "user-top-read",
    "playlist-read-private",  # Smart playlists and the editor also read private playlists
    "playlist-read-collaborative",
]


def get_credentials_cache_path(user_id: str | None) -> Path:
    # Without a user id we use the token of the account that runs TasteBud, which the CLIs rely on
    file_name = f"credentials_{user_id}" if user_id else "credentials"
    return CONFIG.cache_dir / file_name


def has_cached_token(user_id: str) -> bool:
    cache_path = get_credentials_cache_path(user_id)
    if not cache_path.exists():
        return False
    # A token from before a scope was added makes spotipy start an interactive login, which hangs a server
    try:
        cached_scope = json.loads(cache_path.read_text(encoding="utf-8")).get("scope", "")
    except (json.JSONDecodeError, OSError):
        logger.warning("Spotify token cache of user %s is unreadable; they need to connect again", user_id)
        return False
    missing_scope = set(SCOPE) - set(cached_scope.split())
    if missing_scope:
        logger.warning("Spotify token of user %s lacks scope %s; they need to connect again", user_id, missing_scope)
        return False
    return True


def make_spotify_oauth(user_id: str | None, state: str | None = None) -> SpotifyOAuth:
    return SpotifyOAuth(
        client_id=CONFIG.spotipy_client_id,
        client_secret=CONFIG.spotipy_client_secret.get_secret_value(),
        redirect_uri=CONFIG.spotipy_redirect_uri,
        scope=SCOPE,
        cache_handler=CacheFileHandler(cache_path=get_credentials_cache_path(user_id)),
        state=state,
    )
