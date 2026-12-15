import logging

import uvicorn
from fastapi import APIRouter, FastAPI

from application.playlist_manager.service import make_playlist_manager
from interface.api.app_factory import create_app
from interface.api.playlist_manager.models import (
    CombinePlaylistsRequest,
    CombinePlaylistsResponse,
    GetPlaylistsResponse,
    PlaylistRef,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# Plain defs, so FastAPI runs the blocking Spotify calls in a thread
@router.get("/api/v1/playlists/{user_id}")
def get_playlists(user_id: str) -> GetPlaylistsResponse:
    logger.info("Received request to get all playlists for user %s", user_id)
    playlists = make_playlist_manager(user_id).get_all_playlists_for_user_id(user_id)
    return GetPlaylistsResponse(
        user_id=user_id,
        playlists=[PlaylistRef.model_validate(pl.model_dump()) for pl in playlists],
    )


@router.post("/api/v1/playlists/{user_id}/combine")
def combine_playlists(user_id: str, body: CombinePlaylistsRequest) -> CombinePlaylistsResponse:
    logger.info("Received combine request for user %s to combine %d playlists", user_id, len(body.playlist_ids))
    combined_playlist = make_playlist_manager(user_id).create_combined_playlist(
        user_id=user_id,
        playlist_ids=body.playlist_ids,
        combined_playlist_name=body.combined_playlist_name or None,
    )
    return CombinePlaylistsResponse(combined_playlist=PlaylistRef.model_validate(combined_playlist.model_dump()))


app: FastAPI = create_app("Playlist Manager Service", [router])
__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
