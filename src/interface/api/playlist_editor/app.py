import logging
from typing import Annotated

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse

from application.music_provider import MusicProvider
from application.playlist_editor import PlaylistChangedError, PlaylistEditor, PlaylistHasLocalTracksError
from domain.playlists.edits import remove_positions, select_positions, sort_tracks
from domain.playlists.models import Track
from domain.smart_playlists.rules import deduplicate_tracks
from interface.api.app_factory import create_app
from interface.api.dependencies import get_music_provider
from interface.api.playlist_editor.models import (
    CopyTracksRequest,
    CopyTracksResponse,
    EditRequest,
    EditResponse,
    GetPlaylistTracksResponse,
    MoveTracksRequest,
    RemoveTracksRequest,
    SaveTracksRequest,
    SortTracksRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter()

ProviderDependency = Annotated[MusicProvider, Depends(get_music_provider)]


def _check_positions(loaded_tracks: list[Track], positions: set[int]) -> None:
    out_of_range = sorted(position for position in positions if not 0 <= position < len(loaded_tracks))
    if out_of_range:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Positions {out_of_range} are outside the {len(loaded_tracks)} loaded tracks",
        )


def _save(provider: MusicProvider, playlist_id: str, loaded_tracks: list[Track], new_tracks: list[Track]) -> None:
    PlaylistEditor(provider).save(playlist_id, loaded_tracks=loaded_tracks, new_tracks=new_tracks)


# Plain defs, so FastAPI runs the blocking Spotify calls in a thread
@router.get("/api/v1/playlists/{user_id}/{playlist_id}/tracks")
def get_playlist_tracks(user_id: str, playlist_id: str, provider: ProviderDependency) -> GetPlaylistTracksResponse:
    logger.info("Loading tracks of playlist %s for user %s", playlist_id, user_id)
    return GetPlaylistTracksResponse(playlist_id=playlist_id, tracks=provider.fetch_playlist_tracks(playlist_id))


@router.post("/api/v1/playlists/{user_id}/{playlist_id}/save")
def save_tracks(playlist_id: str, body: SaveTracksRequest, provider: ProviderDependency) -> EditResponse:
    _save(provider, playlist_id, loaded_tracks=body.loaded_tracks, new_tracks=body.new_tracks)
    return EditResponse(tracks=body.new_tracks, n_changed_tracks=len(body.new_tracks))


@router.post("/api/v1/playlists/{user_id}/{playlist_id}/remove")
def remove_tracks(playlist_id: str, body: RemoveTracksRequest, provider: ProviderDependency) -> EditResponse:
    _check_positions(body.loaded_tracks, body.positions)
    new_tracks = remove_positions(body.loaded_tracks, body.positions)
    _save(provider, playlist_id, loaded_tracks=body.loaded_tracks, new_tracks=new_tracks)
    return EditResponse(tracks=new_tracks, n_changed_tracks=len(body.positions))


@router.post("/api/v1/playlists/{user_id}/{playlist_id}/deduplicate")
def deduplicate_playlist(playlist_id: str, body: EditRequest, provider: ProviderDependency) -> EditResponse:
    new_tracks = deduplicate_tracks(body.loaded_tracks)
    n_duplicates = len(body.loaded_tracks) - len(new_tracks)
    # Nothing to remove, so nothing is written and a playlist with local files stays untouched
    if n_duplicates == 0:
        return EditResponse(tracks=body.loaded_tracks, n_changed_tracks=0)
    _save(provider, playlist_id, loaded_tracks=body.loaded_tracks, new_tracks=new_tracks)
    return EditResponse(tracks=new_tracks, n_changed_tracks=n_duplicates)


@router.post("/api/v1/playlists/{user_id}/{playlist_id}/sort")
def sort_playlist(playlist_id: str, body: SortTracksRequest, provider: ProviderDependency) -> EditResponse:
    new_tracks = sort_tracks(body.loaded_tracks, body.sort_key, descending=body.descending)
    n_moved = sum(old.uri != new.uri for old, new in zip(body.loaded_tracks, new_tracks, strict=True))
    if n_moved == 0:
        return EditResponse(tracks=body.loaded_tracks, n_changed_tracks=0)
    _save(provider, playlist_id, loaded_tracks=body.loaded_tracks, new_tracks=new_tracks)
    return EditResponse(tracks=new_tracks, n_changed_tracks=n_moved)


@router.post("/api/v1/playlists/{user_id}/{playlist_id}/copy")
def copy_tracks(playlist_id: str, body: CopyTracksRequest, provider: ProviderDependency) -> CopyTracksResponse:
    logger.info("Copying %s tracks from playlist %s to %s", len(body.tracks), playlist_id, body.target_playlist_id)
    PlaylistEditor(provider).copy_tracks(body.target_playlist_id, body.tracks)
    return CopyTracksResponse(n_copied_tracks=sum(not track.is_local for track in body.tracks))


@router.post("/api/v1/playlists/{user_id}/{playlist_id}/move")
def move_tracks(playlist_id: str, body: MoveTracksRequest, provider: ProviderDependency) -> EditResponse:
    if body.target_playlist_id == playlist_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Pick another playlist to move the tracks to"
        )
    _check_positions(body.loaded_tracks, body.positions)
    remaining_tracks = remove_positions(body.loaded_tracks, body.positions)
    PlaylistEditor(provider).move_tracks(
        playlist_id,
        loaded_tracks=body.loaded_tracks,
        remaining_tracks=remaining_tracks,
        moved_tracks=select_positions(body.loaded_tracks, body.positions),
        target_playlist_id=body.target_playlist_id,
    )
    return EditResponse(tracks=remaining_tracks, n_changed_tracks=len(body.positions))


async def _playlist_changed_handler(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"reason": str(exc)})


async def _playlist_has_local_tracks_handler(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"reason": str(exc)})


app: FastAPI = create_app("Playlist Editor Service", [router])
app.add_exception_handler(PlaylistChangedError, _playlist_changed_handler)
app.add_exception_handler(PlaylistHasLocalTracksError, _playlist_has_local_tracks_handler)
__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)
