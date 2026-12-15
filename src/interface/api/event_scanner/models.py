import datetime

from pydantic import BaseModel, Field

from application.event_scanner.event_sources.event_source_base import EventSourceType
from application.event_scanner.gig_preview import MAX_PREVIEW_ARTISTS
from application.event_scanner.show_scan import LastFMPeriodOption
from domain.events.models import Event
from domain.playlists.models import Playlist


class EventSourceOverview(BaseModel):
    event_source_type: EventSourceType
    genres: list[str]


class GetEventSourceInfoResponse(BaseModel):
    event_source_overviews: list[EventSourceOverview]
    lastfm_periods: list[LastFMPeriodOption] = list(LastFMPeriodOption)
    max_preview_artists: int = MAX_PREVIEW_ARTISTS


class PodiuminfoSearchParams(BaseModel):
    start_date: datetime.date | None = None  # The event source defaults to today
    genre: str | None = None


class FindEventsRequest(BaseModel):
    podiuminfo_params: PodiuminfoSearchParams | None = None


class FindEventsResponse(BaseModel):
    events: list[Event]


class SourceSearch(BaseModel):
    source: EventSourceType
    genre: str | None = None


class LastFMRanking(BaseModel):
    username: str = Field(min_length=1)
    period: LastFMPeriodOption = LastFMPeriodOption.TWELVE_MONTHS


class ScanShowsRequest(BaseModel):
    start_date: datetime.date
    sources: list[SourceSearch] = Field(min_length=1)
    lastfm: LastFMRanking | None = None


class Show(BaseModel):
    event: Event
    hype: int | None
    similar_to: list[str]
    distance_km: int | None


class ScanShowsResponse(BaseModel):
    shows: list[Show]  # Highest hype first with LastFM ranking, else soonest first


class CalendarRequest(BaseModel):
    events: list[Event] = Field(min_length=1)


class GigPreviewRequest(BaseModel):
    user_id: str = Field(min_length=1)
    events: list[Event] = Field(min_length=1)  # In the order their artists should play
    playlist_name: str = Field(min_length=1)
    n_tracks_per_artist: int = Field(default=2, ge=1, le=3)


class GigPreviewResponse(BaseModel):
    playlist: Playlist
    missing_artist_names: list[str]
