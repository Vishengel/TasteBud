from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from application.listening_history.history_sources import HistoryTrackFinder
from application.smart_playlists.builder import build_smart_playlist_tracks
from domain.listening_history.models import Play, PlaySource
from domain.smart_playlists.models import SmartPlaylist, SourceKind, TrackSource
from infrastructure.storage.database import Database
from infrastructure.storage.play_repository import PlayRepository
from tests.fake_music_provider import FakeMusicProvider, make_track

NOW: datetime = datetime(2026, 12, 15, 3, 0, tzinfo=UTC)


@pytest.fixture
def play_repository(tmp_path: Path) -> PlayRepository:
    return PlayRepository(Database(path=tmp_path / "tastebud.sqlite3"))


def _add_plays(
    play_repository: PlayRepository,
    track_name: str,
    days_ago: list[int],
    source: PlaySource = PlaySource.SPOTIFY_EXPORT,
    ms_played: int | None = 200_000,
) -> None:
    play_repository.add_plays(
        Play(
            user_id="jelle",
            played_at=NOW - timedelta(days=day, minutes=index),
            artist_name="Sleep",
            track_name=track_name,
            source=source,
            spotify_track_uri=f"spotify:track:{track_name}" if source == PlaySource.SPOTIFY_EXPORT else None,
            ms_played=ms_played if source == PlaySource.SPOTIFY_EXPORT else None,
        )
        for index, day in enumerate(days_ago)
    )


def test_forgotten_favourites_are_last_years_most_played_that_went_quiet(play_repository: PlayRepository):
    _add_plays(play_repository, "Forgotten", days_ago=[360, 361, 362, 363])
    _add_plays(play_repository, "Still loved", days_ago=[360, 361, 362, 10])
    _add_plays(play_repository, "Played once", days_ago=[360])
    _add_plays(play_repository, "Skipped", days_ago=[360, 361, 362], ms_played=5_000)
    _add_plays(play_repository, "Much later", days_ago=[200, 201, 202])

    actual = HistoryTrackFinder(play_repository, FakeMusicProvider()).get_forgotten_favourites("jelle", NOW)

    assert [track.uri for track in actual] == ["spotify:track:Forgotten"]


def test_new_discoveries_are_first_played_this_month(play_repository: PlayRepository):
    _add_plays(play_repository, "New", days_ago=[1, 2, 3])
    _add_plays(play_repository, "Old friend", days_ago=[1, 2, 400])
    _add_plays(play_repository, "Heard once", days_ago=[5])

    actual = HistoryTrackFinder(play_repository, FakeMusicProvider()).get_new_discoveries("jelle", NOW)

    assert [track.uri for track in actual] == ["spotify:track:New"]


def test_lastfm_only_track_is_searched_once_and_remembered(play_repository: PlayRepository):
    _add_plays(play_repository, "Vinyl only", days_ago=[1, 2], source=PlaySource.LASTFM)
    provider = FakeMusicProvider(search_results={("Sleep", "Vinyl only"): make_track("spotify:track:found")})
    finder = HistoryTrackFinder(play_repository, provider)

    first = finder.get_new_discoveries("jelle", NOW)
    second = finder.get_new_discoveries("jelle", NOW)

    pytest.assume([track.uri for track in first] == ["spotify:track:found"])
    pytest.assume([track.uri for track in second] == ["spotify:track:found"])
    pytest.assume(provider.searches == [("Sleep", "Vinyl only")])


def test_track_spotify_lacks_is_searched_again_after_a_month(play_repository: PlayRepository):
    _add_plays(play_repository, "Missing", days_ago=[400, 401, 402], source=PlaySource.LASTFM)
    provider = FakeMusicProvider()
    finder = HistoryTrackFinder(play_repository, provider)
    finder.get_forgotten_favourites("jelle", NOW - timedelta(days=40))

    finder.get_forgotten_favourites("jelle", NOW - timedelta(days=35))
    finder.get_forgotten_favourites("jelle", NOW)

    assert len(provider.searches) == 2


def test_smart_playlist_with_history_source_needs_the_history():
    smart_playlist = SmartPlaylist(
        user_id="jelle",
        name="Throwback",
        sources=[TrackSource(kind=SourceKind.FORGOTTEN_FAVOURITES, label="Forgotten favourites")],
    )

    with pytest.raises(ValueError, match="listening history"):
        build_smart_playlist_tracks(smart_playlist, FakeMusicProvider(), play_repository=None, now=NOW)
