from typing import Protocol

from domain.blend.blend_operations import find_shared_artist_ids, get_top_tracks, merge_profiles
from domain.blend.models import BlendConfig, BlendResult, ScoredTrack, UserTasteProfile
from domain.playlists.models import Playlist


def build_blend_description(user_ids: list[str], config: BlendConfig) -> str:
    weights = ", ".join(f"{k}:{v}" for k, v in config.time_weights.items())
    return (
        f"TasteBud blend of {' + '.join(user_ids)}. "
        f"Scoring: rank-weighted top tracks (time weights: {weights}). "
        f"Target size: {config.target_size}. "
        "Expanded with shared artist top tracks when needed."
    )


class BlendAdapter(Protocol):
    def get_taste_profile(self, user_id: str, time_weights: dict[str, float]) -> UserTasteProfile: ...

    def get_artist_top_tracks(self, artist_id: str) -> list[ScoredTrack]: ...

    def create_playlist(self, user_id: str, name: str, track_uris: list[str], description: str = "") -> Playlist: ...


class BlendEngine:
    def __init__(self, adapters: list[BlendAdapter]):
        self._adapters = adapters

    def create_blend(self, user_ids: list[str], config: BlendConfig) -> BlendResult:
        profiles = [
            adapter.get_taste_profile(user_id, config.time_weights)
            for adapter, user_id in zip(self._adapters, user_ids, strict=True)
        ]

        merged_profile = merge_profiles(profiles)
        tracks = get_top_tracks(merged_profile.scored_tracks, config.target_size)

        if len(tracks) < config.target_size:
            tracks = self._expand_with_artists(tracks, find_shared_artist_ids(profiles), config.target_size)

        return BlendResult(tracks=tracks, n_participants=len(profiles))

    def _expand_with_artists(
        self,
        current: list[ScoredTrack],
        shared_artist_ids: list[str],
        target_size: int,
    ) -> list[ScoredTrack]:
        existing_uris = {track.uri for track in current}
        expansion_adapter = self._adapters[0]
        result = list(current)

        for artist_id in shared_artist_ids:
            if len(result) >= target_size:
                break
            for track in expansion_adapter.get_artist_top_tracks(artist_id):
                if len(result) >= target_size:
                    break
                if track.uri not in existing_uris:
                    result.append(track)
                    existing_uris.add(track.uri)

        return result
