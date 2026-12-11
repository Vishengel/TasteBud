from enum import Enum

from pydantic import BaseModel


class Platform(str, Enum):
    SPOTIFY = "spotify"


class ScoredTrack(BaseModel):
    uri: str
    platform: Platform
    score: float
    artist_ids: list[str]
    name: str = ""
    artist_names: list[str] = []
    contributor_ids: list[str] = []  # Users whose taste profile contains this track


class BlendConfig(BaseModel):
    playlist_name: str
    target_size: int = 50
    time_weights: dict[str, float] = {"long": 0.5, "medium": 0.3, "short": 0.2}


class UserTasteProfile(BaseModel):
    user_id: str
    platform: Platform
    scored_tracks: list[ScoredTrack]
    top_artist_ids: list[str]

    def merge(self, other: "UserTasteProfile") -> "UserTasteProfile":
        merged_tracks: dict[str, ScoredTrack] = {}

        for track in [*self.scored_tracks, *other.scored_tracks]:
            if track.uri not in merged_tracks:
                merged_tracks[track.uri] = track.model_copy()
                continue
            existing = merged_tracks[track.uri]
            existing.score += track.score
            existing.contributor_ids = list(dict.fromkeys([*existing.contributor_ids, *track.contributor_ids]))

        return UserTasteProfile(
            user_id=f"{self.user_id}+{other.user_id}",
            platform=self.platform,
            scored_tracks=list(merged_tracks.values()),
            top_artist_ids=list(dict.fromkeys([*self.top_artist_ids, *other.top_artist_ids])),
        )


class BlendResult(BaseModel):
    tracks: list[ScoredTrack]
    n_participants: int

    @property
    def shared_tracks(self) -> list[ScoredTrack]:
        return [track for track in self.tracks if len(track.contributor_ids) > 1]

    @property
    def n_expansion_tracks(self) -> int:
        return sum(1 for track in self.tracks if not track.contributor_ids)

    def get_n_tracks_per_contributor(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for track in self.tracks:
            for contributor_id in track.contributor_ids:
                counts[contributor_id] = counts.get(contributor_id, 0) + 1
        return counts
