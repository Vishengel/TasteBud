from pydantic import BaseModel, Field

from domain.playlists.models import Playlist, Track


class MatchTracklistRequest(BaseModel):
    text: str = Field(min_length=1)


class TracklistMatchResponse(BaseModel):
    line: str
    track: Track | None  # None when Spotify has no match, or the line is an unreleased "ID - ID"


class MatchTracklistResponse(BaseModel):
    matches: list[TracklistMatchResponse]
    unparsed_lines: list[str]  # Lines that aren't "artist - title"


class CreateTracklistPlaylistRequest(BaseModel):
    name: str = Field(min_length=1)
    tracks: list[Track] = Field(min_length=1)


class CreateTracklistPlaylistResponse(BaseModel):
    playlist: Playlist
