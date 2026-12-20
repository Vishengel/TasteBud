import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from application.listening_history.lastfm_sync import sync_due_lastfm_accounts
from application.music_provider import make_music_provider
from application.smart_playlists.sync import sync_due_smart_playlists
from infrastructure.lastfm.client import LastFMClient
from infrastructure.storage.database import get_default_database
from infrastructure.storage.play_repository import PlayRepository
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository

logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS: int = 10 * 60  # How often to look for work; each job decides itself whether it is due


def _run_due_jobs() -> None:
    database = get_default_database()
    # Listening history first, so smart playlists built from it see the newest plays
    play_repository = PlayRepository(database)
    sync_due_lastfm_accounts(play_repository, fetch_plays=LastFMClient.from_config().fetch_recent_plays)
    sync_due_smart_playlists(
        SmartPlaylistRepository(database),
        make_provider=make_music_provider,
        play_repository=play_repository,
    )


async def _run_jobs_forever() -> None:
    while True:
        try:
            await asyncio.to_thread(_run_due_jobs)
        except Exception:
            # One failed round must not stop the next ones
            logger.exception("Background jobs failed; trying again in %s seconds", CHECK_INTERVAL_SECONDS)
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)


@asynccontextmanager
async def run_background_jobs(_app: FastAPI) -> AsyncIterator[None]:
    """FastAPI lifespan: the jobs run while the server runs and stop with it."""
    logger.info("Starting background jobs, checking every %s seconds", CHECK_INTERVAL_SECONDS)
    task = asyncio.create_task(_run_jobs_forever(), name="background_jobs")
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
