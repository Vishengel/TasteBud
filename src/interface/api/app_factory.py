import logging

from fastapi import APIRouter, FastAPI
from spotipy import SpotifyException

from domain.exceptions import AccountNotConnectedError
from interface.api.exception_handlers import account_not_connected_handler, spotify_exception_handler
from interface.api.health_check import health_router

logger = logging.getLogger(__name__)


def create_app(title: str, routers: list[APIRouter]) -> FastAPI:
    app = FastAPI(title=title)
    for router in [*routers, health_router]:
        app.include_router(router)
    app.add_exception_handler(SpotifyException, spotify_exception_handler)
    app.add_exception_handler(AccountNotConnectedError, account_not_connected_handler)
    logger.info("Created %s", title)
    return app
