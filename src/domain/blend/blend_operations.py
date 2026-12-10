from collections import Counter
from functools import reduce

from domain.blend.models import ScoredTrack, UserTasteProfile


def merge_profiles(profiles: list[UserTasteProfile]) -> UserTasteProfile:
    return reduce(lambda merged, profile: merged.merge(profile), profiles)


def get_top_tracks(tracks: list[ScoredTrack], n_tracks: int) -> list[ScoredTrack]:
    return sorted(tracks, key=lambda track: track.score, reverse=True)[:n_tracks]


def find_shared_artist_ids(profiles: list[UserTasteProfile]) -> list[str]:
    artist_counts = Counter(artist_id for profile in profiles for artist_id in profile.top_artist_ids)
    return [artist_id for artist_id, count in artist_counts.items() if count >= 2]
