from datetime import datetime
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, Field, model_validator

from domain.playlists.models import TopTracksPeriod


class SourceKind(StrEnum):
    PLAYLIST = "playlist"
    SAVED_TRACKS = "saved_tracks"
    TOP_TRACKS = "top_tracks"
    FORGOTTEN_FAVOURITES = "forgotten_favourites"  # From the listening history
    NEW_DISCOVERIES = "new_discoveries"  # From the listening history


class TrackSource(BaseModel):
    kind: SourceKind
    label: str  # Shown in the UI, e.g. the playlist's name when it was picked
    playlist_id: str | None = None
    period: TopTracksPeriod | None = None

    @model_validator(mode="after")
    def check_source_has_its_parameter(self) -> Self:
        if self.kind == SourceKind.PLAYLIST and not self.playlist_id:
            raise ValueError(f"A playlist source needs a playlist_id, got {self}")
        if self.kind == SourceKind.TOP_TRACKS and self.period is None:
            raise ValueError(f"A top tracks source needs a period, got {self}")
        return self


class SmartPlaylistRules(BaseModel):
    """Applied in field order after the sources are merged; a new rule is a field here plus a filter function."""

    deduplicate: bool = True
    max_n_tracks: int | None = Field(default=None, gt=0)


class SmartPlaylist(BaseModel):
    id: int | None = None  # Set by the database
    user_id: str
    name: str = Field(min_length=1)
    sources: list[TrackSource] = Field(min_length=1)
    rules: SmartPlaylistRules = SmartPlaylistRules()
    target_playlist_id: str | None = None  # Created on the first sync
    last_synced_at: datetime | None = None
    last_sync_error: str | None = None
    n_tracks: int | None = None  # Number of tracks written by the last successful sync
