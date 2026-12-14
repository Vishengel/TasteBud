from enum import StrEnum

from domain.playlists.models import Track


class SortKey(StrEnum):
    NAME = "name"
    ARTIST = "artist"
    ALBUM = "album"
    DURATION = "duration"


def _get_sort_value(track: Track, sort_key: SortKey) -> str | int:
    if sort_key == SortKey.NAME:
        return track.name.casefold()
    if sort_key == SortKey.ARTIST:
        return track.artists_text.casefold()
    if sort_key == SortKey.ALBUM:
        return track.album_name.casefold()
    if sort_key == SortKey.DURATION:
        return track.duration_ms or 0
    raise ValueError(f"Sorting by {sort_key} is not implemented")


def sort_tracks(tracks: list[Track], sort_key: SortKey, descending: bool = False) -> list[Track]:
    # Python's sort is stable, so tracks with the same value keep their current order
    return sorted(tracks, key=lambda track: _get_sort_value(track, sort_key), reverse=descending)


def select_positions(tracks: list[Track], positions: set[int]) -> list[Track]:
    return [track for position, track in enumerate(tracks) if position in positions]


def remove_positions(tracks: list[Track], positions: set[int]) -> list[Track]:
    # Positions, not URIs: removing one of two copies of a track must keep the other
    return [track for position, track in enumerate(tracks) if position not in positions]
