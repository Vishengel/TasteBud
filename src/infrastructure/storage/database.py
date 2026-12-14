import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from functools import cache
from pathlib import Path

from common.config import BaseConfig

logger = logging.getLogger(__name__)

DEFAULT_DATABASE_PATH: Path = BaseConfig.data_dir / "tastebud.sqlite3"

# Each entry upgrades the schema by one version; append new ones, never edit one that has shipped
MIGRATIONS: list[str] = [
    """
    CREATE TABLE smart_playlists (
        id INTEGER PRIMARY KEY,
        user_id TEXT NOT NULL,
        name TEXT NOT NULL,
        definition TEXT NOT NULL,  -- Sources and rules as JSON
        target_playlist_id TEXT,
        last_synced_at TEXT,  -- ISO 8601 in UTC
        last_sync_error TEXT,
        n_tracks INTEGER
    );
    CREATE INDEX smart_playlists_user_id ON smart_playlists (user_id);
    """,
    """
    CREATE TABLE plays (
        id INTEGER PRIMARY KEY,
        user_id TEXT NOT NULL,
        played_at TEXT NOT NULL,  -- Start of the play, ISO 8601 in UTC without fractions, so text order is time order
        artist_name TEXT NOT NULL,
        track_name TEXT NOT NULL,
        artist_key TEXT NOT NULL,  -- Normalized names, to match plays from different sources
        track_key TEXT NOT NULL,
        source TEXT NOT NULL,
        album_name TEXT,
        spotify_track_uri TEXT,
        ms_played INTEGER,
        skipped INTEGER
    );
    CREATE UNIQUE INDEX plays_unique ON plays (user_id, source, played_at, artist_key, track_key);
    CREATE INDEX plays_user_played_at ON plays (user_id, played_at);
    CREATE INDEX plays_user_track ON plays (user_id, artist_key, track_key);
    """,
    """
    CREATE TABLE lastfm_accounts (
        user_id TEXT PRIMARY KEY,
        lastfm_username TEXT NOT NULL,
        last_synced_at TEXT  -- ISO 8601 in UTC
    );
    """,
    """
    CREATE TABLE spotify_track_matches (
        artist_key TEXT NOT NULL,
        track_key TEXT NOT NULL,
        spotify_track_uri TEXT,  -- NULL when Spotify had no match
        matched_at TEXT NOT NULL,  -- ISO 8601 in UTC
        PRIMARY KEY (artist_key, track_key)
    );
    """,
]


class Database:
    """SQLite database on disk. Opens a connection per unit of work, so it is safe to use from worker threads."""

    def __init__(self, path: Path = DEFAULT_DATABASE_PATH, migrations: list[str] | None = None):
        self.path = path
        self.migrations = MIGRATIONS if migrations is None else migrations
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._migrate()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @property
    def schema_version(self) -> int:
        with self.connect() as connection:
            return connection.execute("PRAGMA user_version").fetchone()[0]

    def _migrate(self) -> None:
        with self.connect() as connection:
            # WAL lets the background jobs write while a page reads
            connection.execute("PRAGMA journal_mode = WAL")
        current_version = self.schema_version
        for version, migration in enumerate(self.migrations[current_version:], start=current_version + 1):
            logger.info("Migrating database %s to schema version %s", self.path, version)
            with self.connect() as connection:
                connection.executescript(f"BEGIN; {migration}; PRAGMA user_version = {version}; COMMIT;")


@cache
def get_default_database() -> Database:
    # One instance per process, so the migrations run once
    return Database()
