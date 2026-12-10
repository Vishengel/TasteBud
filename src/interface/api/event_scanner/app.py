import logging

import uvicorn
from fastapi import APIRouter, FastAPI, Request

from application.event_scanner.event_sources.event_source_base import EventSourceType
from application.event_scanner.event_sources.event_source_factory import event_source_factory
from interface.api.app_factory import create_app
from interface.api.event_scanner.models import (
    EventSourceOverview,
    FindEventsRequest,
    FindEventsResponse,
    GetEventSourceInfoResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/api/v1/events/find")
async def get_event_source_info(request: Request) -> GetEventSourceInfoResponse:
    event_source_overviews = []
    for event_source_type in list(EventSourceType):
        event_source = request.app.state.event_sources[event_source_type]
        event_source_overviews.append(
            EventSourceOverview(event_source_type=event_source.event_source_type, genres=event_source.get_genres())
        )
    return GetEventSourceInfoResponse(event_source_overviews=event_source_overviews)


@router.post("/api/v1/events/find")
async def find_events(request: Request, find_events_request: FindEventsRequest) -> FindEventsResponse:
    logger.info("Received request to get all events with parameters: %s", find_events_request)
    events = []

    if find_events_request.podiuminfo_params:
        params = find_events_request.podiuminfo_params
        new_events = await request.app.state.event_sources[EventSourceType.PODIUMINFO].find_events(
            start_date=params.start_date,
            genre=params.genre,
        )
        events.extend(new_events)

    return FindEventsResponse(events=events)


app: FastAPI = create_app("Event Scanner Service", [router])
# Mounted sub-apps never run their own lifespan, so the cheap event sources are created here
app.state.event_sources = event_source_factory(set(EventSourceType))
__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
