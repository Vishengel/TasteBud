from requests import RequestException
from spotipy import SpotifyException


class EmptySpotifyResponseError(ValueError):
    pass


# What a Spotify call can raise when Spotify or the network fails; a background job logs these and carries on
SPOTIFY_REQUEST_ERRORS: tuple[type[Exception], ...] = (SpotifyException, RequestException, EmptySpotifyResponseError)
