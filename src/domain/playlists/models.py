from enum import StrEnum

from pydantic import BaseModel

LOCAL_TRACK_URI_PREFIX: str = "spotify:local:"


class TopTracksPeriod(StrEnum):
    SHORT = "short"  # About the last four weeks
    MEDIUM = "medium"  # About the last six months
    LONG = "long"  # About the last year


class Playlist(BaseModel):
    id: str
    name: str
    external_url: str
    n_tracks: int
    owner_id: str
    generated_by_tastebud: bool = False

    def __hash__(self):
        return hash(self.id)


class Track(BaseModel):
    uri: str
    name: str = ""
    artist_names: list[str] = []
    album_name: str = ""
    isrc: str | None = None
    duration_ms: int | None = None

    @property
    def is_local(self) -> bool:
        # Local files can be read from a playlist, but the API can't add them back
        return self.uri.startswith(LOCAL_TRACK_URI_PREFIX)

    @property
    def identity_key(self) -> str:
        # The same recording on a single and an album has two URIs but one ISRC
        return f"isrc:{self.isrc.upper()}" if self.isrc else self.uri

    @property
    def artists_text(self) -> str:
        return ", ".join(self.artist_names)
