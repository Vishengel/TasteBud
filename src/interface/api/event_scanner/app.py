import logging

import uvicorn
from fastapi import APIRouter, FastAPI, HTTPException, Request, Response

from application.event_scanner.event_sources.event_source_base import EventSourceType
from application.event_scanner.event_sources.event_source_factory import event_source_factory
from application.event_scanner.gig_preview import create_gig_preview
from application.event_scanner.preview_source_factory import make_preview_track_source
from application.event_scanner.show_scan import LastFMPeriodOption, scan_shows
from domain.events.calendar import build_ics_calendar
from interface.api.app_factory import create_app
from interface.api.event_scanner.models import (
    CalendarRequest,
    EventSourceOverview,
    FindEventsRequest,
    FindEventsResponse,
    GetEventSourceInfoResponse,
    GigPreviewRequest,
    GigPreviewResponse,
    ScanShowsRequest,
    ScanShowsResponse,
    Show,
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


@router.post("/api/v1/shows/scan")
async def scan_shows_endpoint(request: Request, body: ScanShowsRequest) -> ScanShowsResponse:
    logger.info("Received request to scan shows with parameters: %s", body)
    shows = await scan_shows(
        event_sources=request.app.state.event_sources,
        genre_by_source={search.source: search.genre for search in body.sources},
        start_date=body.start_date,
        lastfm_username=body.lastfm.username if body.lastfm else None,
        lastfm_period=body.lastfm.period if body.lastfm else LastFMPeriodOption.TWELVE_MONTHS,
    )
    return ScanShowsResponse(
        shows=[
            Show(event=show.event, hype=show.hype, similar_to=show.similar_to, distance_km=show.distance_km)
            for show in shows
        ]
    )


@router.post("/api/v1/shows/calendar")
def download_calendar(body: CalendarRequest) -> Response:
    file_name = "tastebud-show.ics" if len(body.events) == 1 else "tastebud-shows.ics"
    return Response(
        content=build_ics_calendar(body.events),
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@router.post("/api/v1/shows/preview-playlist")
def create_gig_preview_playlist(body: GigPreviewRequest) -> GigPreviewResponse:
    source = make_preview_track_source(body.user_id)  # Raises AccountNotConnectedError, mapped to 401
    try:
        preview = create_gig_preview(
            source=source,
            events=body.events,
            playlist_name=body.playlist_name,
            n_tracks_per_artist=body.n_tracks_per_artist,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return GigPreviewResponse(playlist=preview.playlist, missing_artist_names=preview.missing_artist_names)


app: FastAPI = create_app("Event Scanner Service", [router])
# Mounted sub-apps never run their own lifespan, so the cheap event sources are created here
app.state.event_sources = event_source_factory(set(EventSourceType))
__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
