import logging

import uvicorn
from fastapi import APIRouter, FastAPI, HTTPException

from application.blend.adapter_factory import make_adapter
from application.blend.blend_engine import BlendAdapter, BlendEngine, build_blend_description
from domain.exceptions import AccountNotConnectedError
from interface.api.app_factory import create_app
from interface.api.blend.models import BlendRequest, BlendResponse

logger = logging.getLogger(__name__)
router = APIRouter()


# A plain def, so FastAPI runs the blocking Spotify calls in a thread
@router.post("/api/v1/blend")
def create_blend(body: BlendRequest) -> BlendResponse:
    all_participants = [body.initiator, *body.participants]
    all_user_ids = [participant.user_id for participant in all_participants]
    logger.info("Received blend request for users: %s", all_user_ids)

    adapters: list[BlendAdapter] = []
    missing_user_ids: list[str] = []
    for participant in all_participants:
        try:
            adapters.append(make_adapter(participant.user_id, participant.platform))
        except AccountNotConnectedError:
            missing_user_ids.append(participant.user_id)
    if missing_user_ids:
        raise HTTPException(
            status_code=401,
            detail=f"Not connected yet: {', '.join(missing_user_ids)}. Ask them to connect Spotify first",
        )

    blend = BlendEngine(adapters).create_blend(all_user_ids, body.config)
    playlist = adapters[0].create_playlist(
        user_id=body.initiator.user_id,
        name=body.config.playlist_name,
        track_uris=[track.uri for track in blend.tracks],
        description=build_blend_description(all_user_ids, body.config),
    )
    return BlendResponse(
        playlist=playlist,
        tracks=blend.tracks,
        n_shared_tracks=len(blend.shared_tracks),
        n_tracks_per_contributor=blend.get_n_tracks_per_contributor(),
        n_expansion_tracks=blend.n_expansion_tracks,
    )


app: FastAPI = create_app("Blend Service", [router])
__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
