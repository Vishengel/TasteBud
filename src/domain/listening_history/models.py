from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from domain.text import normalize_name


class PlaySource(StrEnum):
    SPOTIFY_EXPORT = "spotify_export"
    LASTFM = "lastfm"


@dataclass(frozen=True)
class Play:
    user_id: str
    played_at: datetime  # When the play started, in UTC
    artist_name: str
    track_name: str
    source: PlaySource
    album_name: str | None = None
    spotify_track_uri: str | None = None
    ms_played: int | None = None  # Only known for Spotify plays
    skipped: bool | None = None
    id: int | None = field(default=None, compare=False)  # Set by the database

    def __post_init__(self):
        if self.played_at.tzinfo is None:
            raise ValueError(f"played_at needs a time zone, got {self.played_at}")

    @property
    def played_at_utc(self) -> datetime:
        return self.played_at.astimezone(UTC).replace(microsecond=0)

    @property
    def artist_key(self) -> str:
        return normalize_name(self.artist_name)

    @property
    def track_key(self) -> str:
        return normalize_name(self.track_name)
