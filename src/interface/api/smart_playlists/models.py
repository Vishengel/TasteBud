from pydantic import BaseModel, Field

from domain.smart_playlists.models import SmartPlaylist, SmartPlaylistRules, TrackSource


class SmartPlaylistDraft(BaseModel):
    name: str = Field(min_length=1)
    sources: list[TrackSource] = Field(min_length=1)  # Merged in this order, so earlier sources win a max length
    rules: SmartPlaylistRules = SmartPlaylistRules()


class GetSmartPlaylistsResponse(BaseModel):
    user_id: str
    smart_playlists: list[SmartPlaylist]


class GetSourceOptionsResponse(BaseModel):
    sources: list[TrackSource]
