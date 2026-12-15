import logging

from nicegui import ui
from starlette.requests import Request

from interface.ui.layout import common_layout
from interface.ui.login.login_page import LoginPage
from interface.ui.login.success_page import SuccessPage

logger = logging.getLogger(__name__)

# The Spotify callback moved to the JSON API (interface.api.spotify_auth), which redirects to the pages below


@ui.page("/login")
async def login_page(request: Request):
    """Login page. Reads ?error query param to show inline error messages."""
    error = request.query_params.get("error")
    page = LoginPage(error=error)
    await common_layout(page, active_route="/login")


@ui.page("/login/success")
async def login_success_page(request: Request):
    """Login success page. Reads user_id from query params and displays Spotify profile."""
    user_id = request.query_params.get("user_id", "")
    page = SuccessPage(user_id=user_id)
    await common_layout(page, active_route="/login")
