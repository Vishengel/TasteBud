import logging
from typing import Annotated

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Response, status

from application.music_provider import MusicProvider
from application.smart_playlists.source_options import get_source_options
from application.smart_playlists.sync import sync_smart_playlist
from application.storage import (
    PlayRepository,
    SmartPlaylistRepository,
    make_play_repository,
    make_smart_playlist_repository,
)
from domain.smart_playlists.models import SmartPlaylist
from interface.api.app_factory import create_app
from interface.api.dependencies import get_music_provider
from interface.api.smart_playlists.models import GetSmartPlaylistsResponse, GetSourceOptionsResponse, SmartPlaylistDraft

logger = logging.getLogger(__name__)
router = APIRouter()

ProviderDependency = Annotated[MusicProvider, Depends(get_music_provider)]
RepositoryDependency = Annotated[SmartPlaylistRepository, Depends(make_smart_playlist_repository)]
PlayRepositoryDependency = Annotated[PlayRepository, Depends(make_play_repository)]


def _get_own_smart_playlist(repository: SmartPlaylistRepository, user_id: str, smart_playlist_id: int) -> SmartPlaylist:
    try:
        smart_playlist = repository.get(smart_playlist_id)
    except KeyError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    # Another user's id gets the same answer as a missing one, so ids can't be probed
    if smart_playlist.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"No smart playlist with id {smart_playlist_id}"
        )
    return smart_playlist


# Plain defs, so FastAPI runs the blocking Spotify and SQLite calls in a thread
@router.get("/api/v1/smart-playlists/{user_id}")
def list_smart_playlists(user_id: str, repository: RepositoryDependency) -> GetSmartPlaylistsResponse:
    return GetSmartPlaylistsResponse(user_id=user_id, smart_playlists=repository.list_for_user(user_id))


@router.get("/api/v1/smart-playlists/{user_id}/sources")
def list_source_options(
    user_id: str,
    provider: ProviderDependency,
    play_repository: PlayRepositoryDependency,
) -> GetSourceOptionsResponse:
    has_listening_history = bool(play_repository.count_plays(user_id))
    sources = get_source_options(provider.fetch_playlists(), has_listening_history=has_listening_history)
    return GetSourceOptionsResponse(sources=sources)


@router.post("/api/v1/smart-playlists/{user_id}", status_code=status.HTTP_201_CREATED)
def create_smart_playlist(user_id: str, body: SmartPlaylistDraft, repository: RepositoryDependency) -> SmartPlaylist:
    logger.info("Creating smart playlist %s for user %s", body.name, user_id)
    return repository.save(SmartPlaylist(user_id=user_id, name=body.name, sources=body.sources, rules=body.rules))


@router.put("/api/v1/smart-playlists/{user_id}/{smart_playlist_id}")
def update_smart_playlist(
    user_id: str,
    smart_playlist_id: int,
    body: SmartPlaylistDraft,
    repository: RepositoryDependency,
) -> SmartPlaylist:
    existing = _get_own_smart_playlist(repository, user_id, smart_playlist_id)
    updated = existing.model_copy(update={"name": body.name, "sources": body.sources, "rules": body.rules})
    return repository.save(updated)


@router.delete("/api/v1/smart-playlists/{user_id}/{smart_playlist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_smart_playlist(user_id: str, smart_playlist_id: int, repository: RepositoryDependency) -> Response:
    # The Spotify playlist stays; it only stops updating
    _get_own_smart_playlist(repository, user_id, smart_playlist_id)
    repository.delete(smart_playlist_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/api/v1/smart-playlists/{user_id}/{smart_playlist_id}/sync")
def sync_smart_playlist_now(
    user_id: str,
    smart_playlist_id: int,
    provider: ProviderDependency,
    repository: RepositoryDependency,
    play_repository: PlayRepositoryDependency,
) -> SmartPlaylist:
    smart_playlist = _get_own_smart_playlist(repository, user_id, smart_playlist_id)
    return sync_smart_playlist(smart_playlist, provider, repository, play_repository=play_repository)


app: FastAPI = create_app("Smart Playlists Service", [router])
__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)
