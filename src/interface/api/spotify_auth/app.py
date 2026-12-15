import logging

from fastapi import APIRouter, FastAPI, HTTPException, Query, status
from fastapi.responses import RedirectResponse

from application.spotify_auth import (
    SAFE_USER_ID_PATTERN,
    ConnectResult,
    TokenOwnerMismatchError,
    connect_account,
    fetch_profile_if_connected,
    get_authorize_url,
)
from interface.api.app_factory import create_app
from interface.api.spotify_auth.models import AuthorizeUrlResponse, ProfileResponse

logger = logging.getLogger(__name__)

router = APIRouter()
# Spotify redirects to this path, as registered in the Spotify app, so it lives on the root app
callback_router = APIRouter()


@router.get("/api/v1/authorize-url")
def get_authorize_url_endpoint(user_id: str = Query(pattern=SAFE_USER_ID_PATTERN)) -> AuthorizeUrlResponse:
    return AuthorizeUrlResponse(url=get_authorize_url(user_id))


# A plain def, so FastAPI runs the blocking Spotify call in a thread
@router.get("/api/v1/profile/{user_id}")
def get_profile(user_id: str) -> ProfileResponse:
    try:
        profile = fetch_profile_if_connected(user_id)
    except TokenOwnerMismatchError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{user_id} has not connected Spotify")
    return ProfileResponse(user_id=profile.user_id, display_name=profile.display_name)


@callback_router.get("/auth/spotify/callback", include_in_schema=False)
def spotify_callback(code: str | None = None, state: str | None = None, error: str | None = None) -> RedirectResponse:
    """Exchange Spotify's code for a token, then send the user to the result on the Connect page."""
    if error == "access_denied":
        return RedirectResponse("/login?error=cancelled")
    if error or not code or not state:
        logger.warning("OAuth callback missing required params: code=%r state=%r error=%r", code, state, error)
        return RedirectResponse("/login?error=auth_failed")

    result = connect_account(user_id=state, code=code)
    if result != ConnectResult.CONNECTED:
        return RedirectResponse(f"/login?error={result}")
    return RedirectResponse(f"/login/success?user_id={state}")


app: FastAPI = create_app("Spotify Auth Service", [router])
__all__ = ["app", "callback_router"]
