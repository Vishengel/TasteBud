from pydantic import BaseModel, Field

from domain.playlists.edits import SortKey
from domain.playlists.models import Track


class GetPlaylistTracksResponse(BaseModel):
    playlist_id: str
    tracks: list[Track]


class EditRequest(BaseModel):
    # The tracks as the client loaded them, so an edit is refused when the playlist changed in Spotify since
    loaded_tracks: list[Track]


class SaveTracksRequest(EditRequest):
    new_tracks: list[Track]  # For undo and reordering: the whole new track list


class RemoveTracksRequest(EditRequest):
    positions: set[int] = Field(min_length=1)  # Positions in loaded_tracks, counted from 0


class SortTracksRequest(EditRequest):
    sort_key: SortKey
    descending: bool = False


class CopyTracksRequest(BaseModel):
    tracks: list[Track] = Field(min_length=1)
    target_playlist_id: str


class MoveTracksRequest(EditRequest):
    positions: set[int] = Field(min_length=1)
    target_playlist_id: str


class EditResponse(BaseModel):
    tracks: list[Track]  # The playlist's tracks after the edit
    n_changed_tracks: int  # Removed, moved or reordered; 0 means nothing was written


class CopyTracksResponse(BaseModel):
    n_copied_tracks: int  # Local files are left out, because the API can't add them
