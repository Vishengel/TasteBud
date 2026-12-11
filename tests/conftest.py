import os

# Config classes are instantiated at import time, so required settings must exist before any test module imports them
DUMMY_SETTINGS: dict[str, str] = {
    "SPOTIPY_CLIENT_ID": "test-client-id",
    "SPOTIPY_CLIENT_SECRET": "test-client-secret",
    "SPOTIPY_REDIRECT_URI": "http://127.0.0.1:8000/auth/spotify/callback",
    "TASTEDIVE_API_KEY": "test-tastedive-key",
    "LASTFM_API_KEY": "test-lastfm-key",
    "LASTFM_SHARED_SECRET": "test-lastfm-secret",
    "LASTFM_USERNAME": "test-lastfm-user",
    "LASTFM_PASSWORD": "test-lastfm-password",
    "GEONAMES_USERNAME": "test-geonames-user",
    "CITY_OF_RESIDENCE": "Groningen",
}

for setting_name, setting_value in DUMMY_SETTINGS.items():
    os.environ.setdefault(setting_name, setting_value)
