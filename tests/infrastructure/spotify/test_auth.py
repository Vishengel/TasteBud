import json
from pathlib import Path

import pytest

from infrastructure.spotify import auth


@pytest.fixture
def cache_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(auth, "get_credentials_cache_path", lambda user_id: tmp_path / f"credentials_{user_id}")
    return tmp_path


def test_token_with_every_scope_counts_as_connected(cache_dir: Path):
    (cache_dir / "credentials_jelle").write_text(json.dumps({"scope": " ".join(auth.SCOPE)}))

    assert auth.has_cached_token("jelle")


def test_token_missing_a_newer_scope_needs_a_new_login(cache_dir: Path):
    (cache_dir / "credentials_jelle").write_text(json.dumps({"scope": "user-top-read"}))

    assert not auth.has_cached_token("jelle")


def test_unreadable_token_needs_a_new_login(cache_dir: Path):
    (cache_dir / "credentials_jelle").write_text("not json")

    assert not auth.has_cached_token("jelle")
