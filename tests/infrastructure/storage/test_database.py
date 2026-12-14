import sqlite3
from pathlib import Path

import pytest

from infrastructure.storage.database import Database

MIGRATIONS: list[str] = [
    "CREATE TABLE fruit (name TEXT NOT NULL)",
    "ALTER TABLE fruit ADD COLUMN colour TEXT",
]


def test_new_database_runs_every_migration(tmp_path: Path):
    database = Database(path=tmp_path / "test.sqlite3", migrations=MIGRATIONS)

    with database.connect() as connection:
        connection.execute("INSERT INTO fruit (name, colour) VALUES ('banana', 'yellow')")

    assert database.schema_version == len(MIGRATIONS)


def test_reopening_database_only_runs_new_migrations(tmp_path: Path):
    path = tmp_path / "test.sqlite3"
    Database(path=path, migrations=MIGRATIONS[:1])
    with Database(path=path, migrations=MIGRATIONS[:1]).connect() as connection:
        connection.execute("INSERT INTO fruit (name) VALUES ('apple')")

    database = Database(path=path, migrations=MIGRATIONS)

    with database.connect() as connection:
        actual = [tuple(row) for row in connection.execute("SELECT name, colour FROM fruit")]
    assert actual == [("apple", None)]


def test_failed_migration_leaves_schema_version_unchanged(tmp_path: Path):
    path = tmp_path / "test.sqlite3"
    Database(path=path, migrations=MIGRATIONS[:1])

    with pytest.raises(sqlite3.OperationalError):
        Database(path=path, migrations=[MIGRATIONS[0], "ALTER TABLE does_not_exist ADD COLUMN x TEXT"])

    assert Database(path=path, migrations=MIGRATIONS[:1]).schema_version == 1
