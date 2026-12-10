from pathlib import Path

from spotipy import CacheFileHandler, SpotifyOAuth

from infrastructure.spotify.config import CONFIG

SCOPE: list[str] = [
    "user-library-read",
    "user-library-modify",
    "playlist-modify-public",
    "playlist-modify-private",
    "user-top-read",
]


def get_credentials_cache_path(user_id: str | None) -> Path:
    # Without a user id we use the token of the account that runs TasteBud, which the CLIs rely on
    file_name = f"credentials_{user_id}" if user_id else "credentials"
    return CONFIG.cache_dir / file_name


def has_cached_token(user_id: str) -> bool:
    return get_credentials_cache_path(user_id).exists()


def make_spotify_oauth(user_id: str | None, state: str | None = None) -> SpotifyOAuth:
    return SpotifyOAuth(
        client_id=CONFIG.spotipy_client_id,
        client_secret=CONFIG.spotipy_client_secret.get_secret_value(),
        redirect_uri=CONFIG.spotipy_redirect_uri,
        scope=SCOPE,
        cache_handler=CacheFileHandler(cache_path=get_credentials_cache_path(user_id)),
        state=state,
    )
