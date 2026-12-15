from pydantic import BaseModel

from domain.blend.models import BlendConfig, Platform, ScoredTrack
from domain.playlists.models import Playlist


class BlendParticipant(BaseModel):
    user_id: str
    platform: Platform = Platform.SPOTIFY


class BlendRequest(BaseModel):
    initiator: BlendParticipant
    participants: list[BlendParticipant]
    config: BlendConfig


class BlendResponse(BaseModel):
    playlist: Playlist
    tracks: list[ScoredTrack]
    n_shared_tracks: int
    n_tracks_per_contributor: dict[str, int]
    n_expansion_tracks: int  # Tracks by artists several people play, that none of them has in their top tracks


class ErrorResponse(BaseModel):
    code: int
    reason: str
