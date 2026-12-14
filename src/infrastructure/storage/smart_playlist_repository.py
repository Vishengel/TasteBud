import sqlite3
from datetime import datetime

from pydantic import BaseModel

from domain.smart_playlists.models import SmartPlaylist, SmartPlaylistRules, TrackSource
from infrastructure.storage.database import Database


class _SmartPlaylistDefinition(BaseModel):
    sources: list[TrackSource]
    rules: SmartPlaylistRules


def _row_to_smart_playlist(row: sqlite3.Row) -> SmartPlaylist:
    definition = _SmartPlaylistDefinition.model_validate_json(row["definition"])
    return SmartPlaylist(
        id=row["id"],
        user_id=row["user_id"],
        name=row["name"],
        sources=definition.sources,
        rules=definition.rules,
        target_playlist_id=row["target_playlist_id"],
        last_synced_at=datetime.fromisoformat(row["last_synced_at"]) if row["last_synced_at"] else None,
        last_sync_error=row["last_sync_error"],
        n_tracks=row["n_tracks"],
    )


class SmartPlaylistRepository:
    def __init__(self, database: Database):
        self.database = database

    def save(self, smart_playlist: SmartPlaylist) -> SmartPlaylist:
        """Insert a new smart playlist or update the name and definition of an existing one."""
        definition = _SmartPlaylistDefinition(sources=smart_playlist.sources, rules=smart_playlist.rules)
        with self.database.connect() as connection:
            if smart_playlist.id is None:
                cursor = connection.execute(
                    "INSERT INTO smart_playlists (user_id, name, definition) VALUES (?, ?, ?)",
                    (smart_playlist.user_id, smart_playlist.name, definition.model_dump_json()),
                )
                return smart_playlist.model_copy(update={"id": cursor.lastrowid})
            connection.execute(
                "UPDATE smart_playlists SET name = ?, definition = ? WHERE id = ?",
                (smart_playlist.name, definition.model_dump_json(), smart_playlist.id),
            )
        return smart_playlist

    def get(self, smart_playlist_id: int) -> SmartPlaylist:
        with self.database.connect() as connection:
            row = connection.execute("SELECT * FROM smart_playlists WHERE id = ?", (smart_playlist_id,)).fetchone()
        if row is None:
            raise KeyError(f"No smart playlist with id {smart_playlist_id}")
        return _row_to_smart_playlist(row)

    def list_for_user(self, user_id: str) -> list[SmartPlaylist]:
        with self.database.connect() as connection:
            rows = connection.execute("SELECT * FROM smart_playlists WHERE user_id = ? ORDER BY id", (user_id,))
            return [_row_to_smart_playlist(row) for row in rows]

    def list_all(self) -> list[SmartPlaylist]:
        with self.database.connect() as connection:
            return [_row_to_smart_playlist(row) for row in connection.execute("SELECT * FROM smart_playlists")]

    def delete(self, smart_playlist_id: int) -> None:
        with self.database.connect() as connection:
            connection.execute("DELETE FROM smart_playlists WHERE id = ?", (smart_playlist_id,))

    def record_sync(
        self,
        smart_playlist_id: int,
        synced_at: datetime,
        target_playlist_id: str | None,
        n_tracks: int | None,
        error: str | None,
    ) -> None:
        # A failed sync keeps the track count of the last good one, so the page can still show it
        with self.database.connect() as connection:
            connection.execute(
                """
                UPDATE smart_playlists
                SET last_synced_at = ?,
                    target_playlist_id = COALESCE(?, target_playlist_id),
                    n_tracks = COALESCE(?, n_tracks),
                    last_sync_error = ?
                WHERE id = ?
                """,
                (synced_at.isoformat(), target_playlist_id, n_tracks, error, smart_playlist_id),
            )
