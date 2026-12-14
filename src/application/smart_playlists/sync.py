import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from application.music_provider import MusicProvider
from application.smart_playlists.builder import build_smart_playlist_tracks
from domain.exceptions import AccountNotConnectedError
from domain.smart_playlists.models import SmartPlaylist
from infrastructure.spotify.config import TASTEBUD_PLAYLIST_WATERMARK
from infrastructure.spotify.exceptions import SPOTIFY_REQUEST_ERRORS
from infrastructure.storage.play_repository import PlayRepository
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository

logger = logging.getLogger(__name__)

SYNC_INTERVAL: timedelta = timedelta(hours=3)
SYNC_ERRORS: tuple[type[Exception], ...] = (AccountNotConnectedError, *SPOTIFY_REQUEST_ERRORS)


def _create_description(smart_playlist: SmartPlaylist) -> str:
    source_labels = " + ".join(source.label for source in smart_playlist.sources)
    return f"Smart playlist of {source_labels}. Manual changes are overwritten. {TASTEBUD_PLAYLIST_WATERMARK}"


def _get_or_create_target_playlist_id(smart_playlist: SmartPlaylist, provider: MusicProvider) -> str:
    own_playlist_ids = {playlist.id for playlist in provider.fetch_playlists()}
    # A target the user removed from their library is made again, so the smart playlist doesn't sync into nothing
    if smart_playlist.target_playlist_id and smart_playlist.target_playlist_id in own_playlist_ids:
        return smart_playlist.target_playlist_id
    logger.info("Creating the Spotify playlist for smart playlist %s", smart_playlist.name)
    return provider.create_playlist(name=smart_playlist.name, description=_create_description(smart_playlist)).id


def sync_smart_playlist(
    smart_playlist: SmartPlaylist,
    provider: MusicProvider,
    repository: SmartPlaylistRepository,
    play_repository: PlayRepository | None = None,
    now: datetime | None = None,
) -> SmartPlaylist:
    """Overwrite the smart playlist's Spotify playlist with the tracks its sources and rules give now."""
    assert smart_playlist.id is not None, "Save a smart playlist before syncing it"
    synced_at = now or datetime.now(UTC)
    tracks = build_smart_playlist_tracks(smart_playlist, provider, play_repository=play_repository, now=synced_at)
    target_playlist_id = _get_or_create_target_playlist_id(smart_playlist, provider)
    provider.replace_playlist_tracks(target_playlist_id, [track.uri for track in tracks])
    repository.record_sync(
        smart_playlist.id,
        synced_at=synced_at,
        target_playlist_id=target_playlist_id,
        n_tracks=len(tracks),
        error=None,
    )
    return repository.get(smart_playlist.id)


def is_sync_due(smart_playlist: SmartPlaylist, now: datetime) -> bool:
    return smart_playlist.last_synced_at is None or now - smart_playlist.last_synced_at >= SYNC_INTERVAL


def sync_due_smart_playlists(
    repository: SmartPlaylistRepository,
    make_provider: Callable[[str], MusicProvider],
    play_repository: PlayRepository | None = None,
    now: datetime | None = None,
) -> None:
    now = now or datetime.now(UTC)
    due_smart_playlists = [
        smart_playlist for smart_playlist in repository.list_all() if is_sync_due(smart_playlist, now)
    ]
    providers: dict[str, MusicProvider] = {}
    for smart_playlist in due_smart_playlists:
        assert smart_playlist.id is not None
        # One failing user or playlist must not stop the others, so the error is stored and shown on the page
        try:
            if smart_playlist.user_id not in providers:
                providers[smart_playlist.user_id] = make_provider(smart_playlist.user_id)
            provider = providers[smart_playlist.user_id]
            sync_smart_playlist(smart_playlist, provider, repository, play_repository=play_repository, now=now)
        except SYNC_ERRORS as e:
            logger.warning("Syncing smart playlist %s failed: %s", smart_playlist.name, e)
            repository.record_sync(
                smart_playlist.id, synced_at=now, target_playlist_id=None, n_tracks=None, error=str(e)
            )
