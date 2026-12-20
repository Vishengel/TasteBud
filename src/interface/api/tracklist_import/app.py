import logging
from typing import Annotated

import uvicorn
from fastapi import APIRouter, Depends, FastAPI

from application.music_provider import MusicProvider
from application.tracklist_import import create_playlist_from_tracks, match_tracklist
from domain.playlists.tracklist import parse_tracklist
from interface.api.app_factory import create_app
from interface.api.dependencies import get_music_provider
from interface.api.tracklist_import.models import (
    CreateTracklistPlaylistRequest,
    CreateTracklistPlaylistResponse,
    MatchTracklistRequest,
    MatchTracklistResponse,
    TracklistMatchResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()

ProviderDependency = Annotated[MusicProvider, Depends(get_music_provider)]


# Plain defs, so FastAPI runs the blocking Spotify calls in a thread
@router.post("/api/v1/tracklists/{user_id}/match")
def match_tracklist_text(
    user_id: str, body: MatchTracklistRequest, provider: ProviderDependency
) -> MatchTracklistResponse:
    parsed_tracklist = parse_tracklist(body.text)
    logger.info("Matching %s tracklist lines for user %s", len(parsed_tracklist.entries), user_id)
    matches = match_tracklist(provider, parsed_tracklist.entries)
    return MatchTracklistResponse(
        matches=[TracklistMatchResponse(line=match.entry.line, track=match.track) for match in matches],
        unparsed_lines=parsed_tracklist.unparsed_lines,
    )


@router.post("/api/v1/tracklists/{user_id}/playlist")
def create_tracklist_playlist(
    user_id: str, body: CreateTracklistPlaylistRequest, provider: ProviderDependency
) -> CreateTracklistPlaylistResponse:
    logger.info("Creating tracklist playlist %s for user %s", body.name, user_id)
    return CreateTracklistPlaylistResponse(playlist=create_playlist_from_tracks(provider, body.name, body.tracks))


app: FastAPI = create_app("Tracklist Import Service", [router])
__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8006)
