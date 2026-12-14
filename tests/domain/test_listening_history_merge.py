from datetime import UTC, datetime, timedelta

from domain.listening_history.merge import find_lastfm_duplicates_of_spotify_plays
from domain.listening_history.models import Play, PlaySource

START: datetime = datetime(2025, 3, 1, 20, 0, tzinfo=UTC)


def _play(source: PlaySource, minutes: float, track_name: str = "Dopesmoker", artist_name: str = "Sleep") -> Play:
    return Play(
        user_id="jelle",
        played_at=START + timedelta(minutes=minutes),
        artist_name=artist_name,
        track_name=track_name,
        source=source,
    )


def _spotify(minutes: float, **names: str) -> Play:
    return _play(PlaySource.SPOTIFY_EXPORT, minutes, **names)


def _lastfm(minutes: float, **names: str) -> Play:
    return _play(PlaySource.LASTFM, minutes, **names)


def test_scrobble_of_a_spotify_play_is_a_duplicate_despite_spelling():
    scrobble = _lastfm(1, track_name="DOPESMOKER ", artist_name="sleep")

    actual = find_lastfm_duplicates_of_spotify_plays([scrobble], [_spotify(0)])

    assert actual == [scrobble]


def test_scrobble_too_far_from_the_spotify_play_is_kept():
    actual = find_lastfm_duplicates_of_spotify_plays([_lastfm(30)], [_spotify(0), _spotify(60, track_name="Other")])

    assert actual == []


def test_each_spotify_play_explains_only_one_scrobble():
    first_scrobble, repeat_scrobble = _lastfm(0), _lastfm(2)

    actual = find_lastfm_duplicates_of_spotify_plays([first_scrobble, repeat_scrobble], [_spotify(1)])

    assert len(actual) == 1


def test_song_played_twice_on_spotify_matches_both_scrobbles():
    scrobbles = [_lastfm(0), _lastfm(10)]

    actual = find_lastfm_duplicates_of_spotify_plays(scrobbles, [_spotify(0.5), _spotify(10.5)])

    assert actual == scrobbles


def test_scrobble_from_another_player_inside_the_export_period_is_kept():
    vinyl_scrobble = _lastfm(30, track_name="Holy Mountain")

    actual = find_lastfm_duplicates_of_spotify_plays([vinyl_scrobble], [_spotify(0), _spotify(60)])

    assert actual == []


def test_without_spotify_plays_nothing_is_a_duplicate():
    assert find_lastfm_duplicates_of_spotify_plays([_lastfm(0)], []) == []
