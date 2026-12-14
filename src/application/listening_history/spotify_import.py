import logging
from pathlib import Path

from application.listening_history.lastfm_sync import remove_lastfm_duplicates
from infrastructure.spotify.history.streaming_history import get_audio_history_files, read_plays_from_history_file
from infrastructure.storage.play_repository import PlayRepository

logger = logging.getLogger(__name__)


def import_spotify_export(export_dir: Path, user_id: str, repository: PlayRepository) -> int:
    """Store every track play of an extended streaming history export; returns how many plays were new."""
    n_new_plays = 0
    for history_file in get_audio_history_files(export_dir):
        n_new_plays += repository.add_plays(read_plays_from_history_file(history_file, user_id))
    logger.info("Imported %s new plays for %s from %s", n_new_plays, user_id, export_dir)
    remove_lastfm_duplicates(user_id, repository)
    return n_new_plays
