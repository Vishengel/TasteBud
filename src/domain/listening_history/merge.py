import bisect
from collections import defaultdict
from datetime import datetime, timedelta

from domain.listening_history.models import Play

# A LastFM scrobble and the Spotify play it came from start this close together; a pause can stretch the gap
MATCH_TOLERANCE: timedelta = timedelta(minutes=5)


def find_lastfm_duplicates_of_spotify_plays(
    lastfm_plays: list[Play],
    spotify_plays: list[Play],
    tolerance: timedelta = MATCH_TOLERANCE,
) -> list[Play]:
    """
    Find the LastFM plays that are the scrobble of a Spotify export play: same artist and track, close in time.

    Each Spotify play explains at most one scrobble, so listening to a song twice in a row keeps both plays.
    LastFM plays outside the export's period never match, and plays from other players have no Spotify twin.
    """
    if not spotify_plays:
        return []
    export_start = min(play.played_at for play in spotify_plays) - tolerance
    export_end = max(play.played_at for play in spotify_plays) + tolerance

    spotify_starts_per_track: dict[tuple[str, str], list[datetime]] = defaultdict(list)
    for play in spotify_plays:
        spotify_starts_per_track[(play.artist_key, play.track_key)].append(play.played_at)
    for starts in spotify_starts_per_track.values():
        starts.sort()

    duplicates: list[Play] = []
    for lastfm_play in sorted(lastfm_plays, key=lambda play: play.played_at):
        if not export_start <= lastfm_play.played_at <= export_end:
            continue
        starts = spotify_starts_per_track.get((lastfm_play.artist_key, lastfm_play.track_key))
        if not starts:
            continue
        if (match_index := _find_closest_within(starts, lastfm_play.played_at, tolerance)) is not None:
            # Used up, so a second scrobble of the same song needs its own Spotify play
            del starts[match_index]
            duplicates.append(lastfm_play)
    return duplicates


def _find_closest_within(sorted_starts: list[datetime], moment: datetime, tolerance: timedelta) -> int | None:
    insert_index = bisect.bisect_left(sorted_starts, moment)
    candidate_indices = [index for index in (insert_index - 1, insert_index) if 0 <= index < len(sorted_starts)]
    within_tolerance = [index for index in candidate_indices if abs(sorted_starts[index] - moment) <= tolerance]
    if not within_tolerance:
        return None
    return min(within_tolerance, key=lambda index: abs(sorted_starts[index] - moment))
