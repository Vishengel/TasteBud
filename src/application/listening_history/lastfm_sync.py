import logging
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta

from pylast import PyLastError

from domain.listening_history.merge import MATCH_TOLERANCE, find_lastfm_duplicates_of_spotify_plays
from domain.listening_history.models import Play, PlaySource
from infrastructure.storage.play_repository import PlayRepository

logger = logging.getLogger(__name__)

LASTFM_SYNC_INTERVAL: timedelta = timedelta(hours=1)
LASTFM_ERRORS: tuple[type[Exception], ...] = (PyLastError,)  # Also what pylast raises after its own retries

type FetchPlays = Callable[[str, str, datetime | None], Iterable[Play]]  # (lastfm_username, user_id, since)


def remove_lastfm_duplicates(user_id: str, repository: PlayRepository) -> int:
    """Drop scrobbles that the Spotify export already holds, since the export knows more about each play."""
    duplicates = find_lastfm_duplicates_of_spotify_plays(
        lastfm_plays=repository.get_plays(user_id, PlaySource.LASTFM),
        spotify_plays=repository.get_plays(user_id, PlaySource.SPOTIFY_EXPORT),
    )
    repository.delete_plays(duplicates)
    logger.info("Removed %s LastFM plays of %s that the Spotify export also has", len(duplicates), user_id)
    return len(duplicates)


def sync_lastfm_plays(user_id: str, lastfm_username: str, fetch_plays: FetchPlays, repository: PlayRepository) -> int:
    """Store the scrobbles after the newest stored one; returns how many plays were new."""
    since = repository.get_last_played_at(user_id, PlaySource.LASTFM)
    # Stored at the end in one go: LastFM sends newest first, so a half-stored run would leave a gap behind it
    plays = list(fetch_plays(lastfm_username, user_id, since))
    n_new_plays = repository.add_plays(plays)
    # The hourly sync only brings plays from after the export, which can't be duplicates; skip reading everything
    export_period = repository.get_period(user_id, PlaySource.SPOTIFY_EXPORT)
    if export_period and any(play.played_at <= export_period[1] + MATCH_TOLERANCE for play in plays):
        remove_lastfm_duplicates(user_id, repository)
    logger.info("Stored %s new LastFM plays of %s for %s", n_new_plays, lastfm_username, user_id)
    return n_new_plays


def sync_due_lastfm_accounts(repository: PlayRepository, fetch_plays: FetchPlays, now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    for account in repository.list_lastfm_accounts():
        if account.last_synced_at and now - account.last_synced_at < LASTFM_SYNC_INTERVAL:
            continue
        # One failing account must not stop the others; the next run tries again
        try:
            sync_lastfm_plays(account.user_id, account.lastfm_username, fetch_plays, repository)
        except LASTFM_ERRORS as e:
            logger.warning("Syncing LastFM plays of %s failed: %s", account.lastfm_username, e)
            continue
        repository.record_lastfm_sync(account.user_id, now)
