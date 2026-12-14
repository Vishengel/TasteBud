from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from spotipy import SpotifyException

from application.smart_playlists.sync import SYNC_INTERVAL, sync_due_smart_playlists, sync_smart_playlist
from domain.exceptions import AccountNotConnectedError
from domain.smart_playlists.models import SmartPlaylist, SourceKind, TrackSource
from infrastructure.storage.database import Database
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository
from tests.fake_music_provider import FakeMusicProvider, make_track

NOW: datetime = datetime(2026, 12, 15, 2, 0, tzinfo=UTC)


@pytest.fixture
def repository(tmp_path: Path) -> SmartPlaylistRepository:
    return SmartPlaylistRepository(Database(path=tmp_path / "tastebud.sqlite3"))


@pytest.fixture
def provider() -> FakeMusicProvider:
    return FakeMusicProvider(
        playlist_tracks={"running": [make_track("spotify:track:a"), make_track("spotify:track:b")]}
    )


def _save_smart_playlist(repository: SmartPlaylistRepository, user_id: str = "jelle") -> SmartPlaylist:
    return repository.save(
        SmartPlaylist(
            user_id=user_id,
            name="Mix",
            sources=[TrackSource(kind=SourceKind.PLAYLIST, label="Running", playlist_id="running")],
        )
    )


def test_first_sync_creates_target_playlist_and_fills_it(
    repository: SmartPlaylistRepository, provider: FakeMusicProvider
):
    smart_playlist = _save_smart_playlist(repository)

    actual = sync_smart_playlist(smart_playlist, provider, repository, now=NOW)

    target_playlist_id = actual.target_playlist_id or ""
    pytest.assume(
        [track.uri for track in provider.playlist_tracks[target_playlist_id]] == ["spotify:track:a", "spotify:track:b"]
    )
    pytest.assume(actual.n_tracks == 2)
    pytest.assume(actual.last_synced_at == NOW)
    pytest.assume("Running" in provider.playlists[target_playlist_id].name)


def test_second_sync_overwrites_the_same_target(repository: SmartPlaylistRepository, provider: FakeMusicProvider):
    first = sync_smart_playlist(_save_smart_playlist(repository), provider, repository, now=NOW)
    provider.playlist_tracks["running"] = [make_track("spotify:track:c")]

    second = sync_smart_playlist(first, provider, repository, now=NOW)

    pytest.assume(second.target_playlist_id == first.target_playlist_id)
    pytest.assume(
        [track.uri for track in provider.playlist_tracks[second.target_playlist_id or ""]] == ["spotify:track:c"]
    )


def test_target_removed_from_library_is_created_again(repository: SmartPlaylistRepository, provider: FakeMusicProvider):
    first = sync_smart_playlist(_save_smart_playlist(repository), provider, repository, now=NOW)
    del provider.playlists[first.target_playlist_id or ""]

    second = sync_smart_playlist(first, provider, repository, now=NOW)

    assert second.target_playlist_id != first.target_playlist_id


def test_only_due_smart_playlists_are_synced(repository: SmartPlaylistRepository, provider: FakeMusicProvider):
    recent = _save_smart_playlist(repository)
    old = _save_smart_playlist(repository)
    recent_sync_time = NOW - timedelta(minutes=10)
    repository.record_sync(
        recent.id or 0, synced_at=recent_sync_time, target_playlist_id=None, n_tracks=None, error=None
    )
    repository.record_sync(
        old.id or 0, synced_at=NOW - SYNC_INTERVAL, target_playlist_id=None, n_tracks=None, error=None
    )

    sync_due_smart_playlists(repository, make_provider=lambda _user_id: provider, now=NOW)

    pytest.assume(repository.get(recent.id or 0).last_synced_at == recent_sync_time)
    pytest.assume(repository.get(old.id or 0).last_synced_at == NOW)


def test_failing_user_is_recorded_and_others_still_sync(
    repository: SmartPlaylistRepository, provider: FakeMusicProvider
):
    disconnected = _save_smart_playlist(repository, user_id="friend")
    connected = _save_smart_playlist(repository, user_id="jelle")

    def make_provider(user_id: str) -> FakeMusicProvider:
        if user_id == "friend":
            raise AccountNotConnectedError(user_id)
        return provider

    sync_due_smart_playlists(repository, make_provider=make_provider, now=NOW)

    pytest.assume("friend" in (repository.get(disconnected.id or 0).last_sync_error or ""))
    pytest.assume(repository.get(connected.id or 0).n_tracks == 2)


def test_spotify_error_is_recorded(repository: SmartPlaylistRepository, provider: FakeMusicProvider):
    smart_playlist = _save_smart_playlist(repository)

    def fail(playlist_id: str):
        raise SpotifyException(http_status=502, code=-1, msg=f"Bad gateway for {playlist_id}")

    provider.fetch_playlist_tracks = fail

    sync_due_smart_playlists(repository, make_provider=lambda _user_id: provider, now=NOW)

    assert "Bad gateway" in (repository.get(smart_playlist.id or 0).last_sync_error or "")
