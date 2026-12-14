from collections.abc import Callable

from domain.playlists.models import Track
from domain.smart_playlists.models import SmartPlaylistRules

type TrackFilter = Callable[[list[Track]], list[Track]]


def _remove_local_tracks(tracks: list[Track]) -> list[Track]:
    return [track for track in tracks if not track.is_local]


def deduplicate_tracks(tracks: list[Track]) -> list[Track]:
    seen_keys: set[str] = set()
    unique_tracks: list[Track] = []
    for track in tracks:
        if track.identity_key in seen_keys:
            continue
        seen_keys.add(track.identity_key)
        unique_tracks.append(track)
    return unique_tracks


def _make_max_length_filter(max_n_tracks: int) -> TrackFilter:
    return lambda tracks: tracks[:max_n_tracks]


def build_track_filters(rules: SmartPlaylistRules) -> list[TrackFilter]:
    # Local files can't be added to a playlist through the API, so they never make it into one
    track_filters: list[TrackFilter] = [_remove_local_tracks]
    if rules.deduplicate:
        track_filters.append(deduplicate_tracks)
    if rules.max_n_tracks is not None:
        track_filters.append(_make_max_length_filter(rules.max_n_tracks))
    return track_filters


def apply_rules(tracks: list[Track], rules: SmartPlaylistRules) -> list[Track]:
    for track_filter in build_track_filters(rules):
        tracks = track_filter(tracks)
    return tracks
