import logging

import uvicorn
from fastapi import APIRouter, FastAPI

from application.blend.adapter_factory import make_adapter
from application.blend.blend_engine import BlendEngine, build_blend_description
from interface.api.app_factory import create_app
from interface.api.blend.models import BlendRequest, BlendResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/api/v1/blend")
async def create_blend(body: BlendRequest) -> BlendResponse:
    all_participants = [body.initiator, *body.participants]
    logger.info("Received blend request for users: %s", [p.user_id for p in all_participants])

    adapters = [make_adapter(p.user_id, p.platform) for p in all_participants]
    engine = BlendEngine(adapters)

    all_user_ids = [p.user_id for p in all_participants]
    blend = engine.create_blend(all_user_ids, body.config)
    description = build_blend_description(all_user_ids, body.config)
    playlist = adapters[0].create_playlist(
        user_id=body.initiator.user_id,
        name=body.config.playlist_name,
        track_uris=[track.uri for track in blend.tracks],
        description=description,
    )
    return BlendResponse(playlist=playlist)


app: FastAPI = create_app("Blend Service", [router])
__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
