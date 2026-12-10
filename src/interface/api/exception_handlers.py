import logging

from fastapi import Request, status
from fastapi.responses import JSONResponse
from spotipy import SpotifyException

from domain.exceptions import AccountNotConnectedError

logger = logging.getLogger(__name__)


async def spotify_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, SpotifyException)
    logger.error("Spotify error: %s", exc)
    return JSONResponse(status_code=exc.http_status, content={"reason": exc.msg})


async def account_not_connected_handler(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AccountNotConnectedError)
    logger.warning("Request for user %s, who has not connected an account", exc.user_id)
    return JSONResponse(status_code=status.HTTP_401_UNAUTHORIZED, content={"reason": str(exc)})
