import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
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
        id=row["id"],
    )


@dataclass(frozen=True)
class LastFMAccount:
    user_id: str
    lastfm_username: str
    last_synced_at: datetime | None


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

    def get_last_played_at(self, user_id: str, source: PlaySource) -> datetime | None:
        period = self.get_period(user_id, source)
        return period[1] if period else None

    def delete_plays(self, plays: Iterable[Play]) -> None:
        with self.database.connect() as connection:
            connection.executemany("DELETE FROM plays WHERE id = ?", [(play.id,) for play in plays])

    def link_lastfm_account(self, user_id: str, lastfm_username: str) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO lastfm_accounts (user_id, lastfm_username) VALUES (?, ?)
                ON CONFLICT (user_id) DO UPDATE SET lastfm_username = excluded.lastfm_username
                """,
                (user_id, lastfm_username),
            )

    def list_lastfm_accounts(self) -> list[LastFMAccount]:
        with self.database.connect() as connection:
            rows = connection.execute("SELECT user_id, lastfm_username, last_synced_at FROM lastfm_accounts")
            return [
                LastFMAccount(
                    user_id=row["user_id"],
                    lastfm_username=row["lastfm_username"],
                    last_synced_at=datetime.fromisoformat(row["last_synced_at"]) if row["last_synced_at"] else None,
                )
                for row in rows
            ]

    def record_lastfm_sync(self, user_id: str, synced_at: datetime) -> None:
        with self.database.connect() as connection:
            connection.execute(
                "UPDATE lastfm_accounts SET last_synced_at = ? WHERE user_id = ?",
                (_format_timestamp(synced_at), user_id),
            )
