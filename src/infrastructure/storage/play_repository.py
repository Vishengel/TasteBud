import sqlite3
from collections.abc import Iterable
from datetime import datetime

from domain.listening_history.models import Play, PlaySource
from infrastructure.storage.database import Database


def _format_timestamp(timestamp: datetime) -> str:
    return timestamp.isoformat()


def _row_to_play(row: sqlite3.Row) -> Play:
    return Play(
        user_id=row["user_id"],
        played_at=datetime.fromisoformat(row["played_at"]),
        artist_name=row["artist_name"],
        track_name=row["track_name"],
        source=PlaySource(row["source"]),
        album_name=row["album_name"],
        spotify_track_uri=row["spotify_track_uri"],
        ms_played=row["ms_played"],
        skipped=None if row["skipped"] is None else bool(row["skipped"]),
    )


class PlayRepository:
    def __init__(self, database: Database):
        self.database = database

    def add_plays(self, plays: Iterable[Play]) -> int:
        """Store plays, skipping ones already stored, so importing the same file twice changes nothing."""
        rows = [
            (
                play.user_id,
                _format_timestamp(play.played_at_utc),
                play.artist_name,
                play.track_name,
                play.artist_key,
                play.track_key,
                play.source,
                play.album_name,
                play.spotify_track_uri,
                play.ms_played,
                play.skipped,
            )
            for play in plays
        ]
        with self.database.connect() as connection:
            n_changes_before = connection.total_changes
            connection.executemany(
                """
                INSERT OR IGNORE INTO plays (
                    user_id, played_at, artist_name, track_name, artist_key, track_key,
                    source, album_name, spotify_track_uri, ms_played, skipped
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            return connection.total_changes - n_changes_before

    def get_plays(self, user_id: str, source: PlaySource | None = None) -> list[Play]:
        query = "SELECT * FROM plays WHERE user_id = ?"
        parameters: list[str] = [user_id]
        if source is not None:
            query += " AND source = ?"
            parameters.append(source)
        with self.database.connect() as connection:
            return [_row_to_play(row) for row in connection.execute(f"{query} ORDER BY played_at", parameters)]

    def get_period(self, user_id: str, source: PlaySource) -> tuple[datetime, datetime] | None:
        """First and last play from one source, or None without any."""
        with self.database.connect() as connection:
            first, last = connection.execute(
                "SELECT MIN(played_at), MAX(played_at) FROM plays WHERE user_id = ? AND source = ?",
                (user_id, source),
            ).fetchone()
        if first is None:
            return None
        return datetime.fromisoformat(first), datetime.fromisoformat(last)

    def count_plays(self, user_id: str) -> dict[PlaySource, int]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT source, COUNT(*) FROM plays WHERE user_id = ? GROUP BY source",
                (user_id,),
            ).fetchall()
        return {PlaySource(source): n_plays for source, n_plays in rows}
