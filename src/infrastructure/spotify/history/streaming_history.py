import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

from pydantic import BaseModel

from domain.listening_history.models import Play, PlaySource

logger = logging.getLogger(__name__)

# The extended streaming history export splits audio plays over files like Streaming_History_Audio_2019-2021_0.json
AUDIO_HISTORY_FILE_PATTERN: str = "Streaming_History_Audio_*.json"


class StreamingHistoryRecord(BaseModel):
    ts: datetime  # When the play ended, in UTC
    ms_played: int
    master_metadata_track_name: str | None = None
    master_metadata_album_artist_name: str | None = None
    master_metadata_album_album_name: str | None = None
    spotify_track_uri: str | None = None
    skipped: bool | None = None

    def to_play(self, user_id: str) -> Play | None:
        # Podcast episodes and audiobooks have no track name and artist
        if not self.master_metadata_track_name or not self.master_metadata_album_artist_name:
            return None
        return Play(
            user_id=user_id,
            played_at=self.ts - timedelta(milliseconds=self.ms_played),
            artist_name=self.master_metadata_album_artist_name,
            track_name=self.master_metadata_track_name,
            source=PlaySource.SPOTIFY_EXPORT,
            album_name=self.master_metadata_album_album_name,
            spotify_track_uri=self.spotify_track_uri,
            ms_played=self.ms_played,
            skipped=self.skipped,
        )


def get_audio_history_files(export_dir: Path) -> list[Path]:
    history_files = sorted(export_dir.glob(AUDIO_HISTORY_FILE_PATTERN))
    if not history_files:
        raise FileNotFoundError(
            f"No {AUDIO_HISTORY_FILE_PATTERN} files in {export_dir}. "
            "Is this the folder of the extended streaming history, not the account data export?"
        )
    return history_files


def read_plays_from_history_file(history_file: Path, user_id: str) -> list[Play]:
    records = json.loads(history_file.read_text(encoding="utf-8"))
    plays = [play for record in records if (play := StreamingHistoryRecord.model_validate(record).to_play(user_id))]
    logger.info("Read %s plays from %s (%s records)", len(plays), history_file.name, len(records))
    return plays
