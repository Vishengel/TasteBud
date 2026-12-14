import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from domain.listening_history.models import Play, PlaySource
from infrastructure.storage.database import Database

# Shorter plays don't count, the same threshold LastFM uses for a scrobble; LastFM plays have no length
MIN_MS_PLAYED: int = 30_000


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
class PlayedTrack:
    artist_name: str
    track_name: str
    n_plays: int
    spotify_track_uri: str | None


@dataclass(frozen=True)
class SpotifyTrackMatch:
    spotify_track_uri: str | None  # None when Spotify had no match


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

    def get_most_played_tracks(
        self,
        user_id: str,
        start: datetime,
        end: datetime,
        min_plays: int,
        limit: int,
        not_played_since: datetime | None = None,
        first_played_since: datetime | None = None,
    ) -> list[PlayedTrack]:
        """
        Tracks played at least min_plays times between start and end, most played first.

        :param not_played_since: Leave out tracks played at or after this moment.
        :param first_played_since: Only keep tracks whose first play ever is at or after this moment.
        """
        far_future = "9999-12-31T00:00:00+00:00"
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                WITH in_period AS (
                    SELECT artist_key, track_key, MAX(artist_name) AS artist_name, MAX(track_name) AS track_name,
                           COUNT(*) AS n_plays, MAX(spotify_track_uri) AS spotify_track_uri
                    FROM plays
                    WHERE user_id = :user_id AND played_at >= :start AND played_at < :end
                      AND (ms_played IS NULL OR ms_played >= :min_ms_played)
                    GROUP BY artist_key, track_key
                    HAVING COUNT(*) >= :min_plays
                ),
                per_track AS (
                    SELECT artist_key, track_key, MIN(played_at) AS first_played_at, MAX(played_at) AS last_played_at
                    FROM plays
                    WHERE user_id = :user_id
                    GROUP BY artist_key, track_key
                )
                SELECT in_period.*
                FROM in_period JOIN per_track USING (artist_key, track_key)
                WHERE per_track.last_played_at < :not_played_since
                  AND per_track.first_played_at >= :first_played_since
                ORDER BY in_period.n_plays DESC, in_period.artist_key, in_period.track_key
                LIMIT :limit
                """,
                {
                    "user_id": user_id,
                    "start": _format_timestamp(start),
                    "end": _format_timestamp(end),
                    "min_ms_played": MIN_MS_PLAYED,
                    "min_plays": min_plays,
                    "not_played_since": _format_timestamp(not_played_since) if not_played_since else far_future,
                    "first_played_since": _format_timestamp(first_played_since) if first_played_since else "",
                    "limit": limit,
                },
            ).fetchall()
        return [
            PlayedTrack(
                artist_name=row["artist_name"],
                track_name=row["track_name"],
                n_plays=row["n_plays"],
                spotify_track_uri=row["spotify_track_uri"],
            )
            for row in rows
        ]

    def get_spotify_track_match(
        self,
        artist_key: str,
        track_key: str,
        no_match_retry_after: datetime,
    ) -> SpotifyTrackMatch | None:
        """Get the cached Spotify search result for a track, or None to search again. Old misses count as none."""
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT spotify_track_uri, matched_at FROM spotify_track_matches
                WHERE artist_key = ? AND track_key = ?
                """,
                (artist_key, track_key),
            ).fetchone()
        if row is None:
            return None
        if row["spotify_track_uri"] is None and row["matched_at"] < _format_timestamp(no_match_retry_after):
            return None
        return SpotifyTrackMatch(spotify_track_uri=row["spotify_track_uri"])

    def save_spotify_track_match(
        self,
        artist_key: str,
        track_key: str,
        spotify_track_uri: str | None,
        matched_at: datetime,
    ) -> None:
        with self.database.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO spotify_track_matches VALUES (?, ?, ?, ?)",
                (artist_key, track_key, spotify_track_uri, _format_timestamp(matched_at)),
            )
