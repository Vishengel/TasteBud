import asyncio
import logging

from nicegui import app, background_tasks, run

from application.music_provider import make_music_provider
from application.smart_playlists.sync import sync_due_smart_playlists
from infrastructure.storage.database import get_default_database
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository

logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS: int = 10 * 60  # How often to look for work; each job decides itself whether it is due


def _run_due_jobs() -> None:
    sync_due_smart_playlists(SmartPlaylistRepository(get_default_database()), make_provider=make_music_provider)


async def _run_jobs_forever() -> None:
    while True:
        await run.io_bound(_run_due_jobs)
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)


def start_background_jobs() -> None:
    logger.info("Starting background jobs, checking every %s seconds", CHECK_INTERVAL_SECONDS)
    background_tasks.create(_run_jobs_forever(), name="background_jobs")


app.on_startup(start_background_jobs)
