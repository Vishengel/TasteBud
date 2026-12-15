from infrastructure.storage.database import get_default_database
from infrastructure.storage.play_repository import PlayRepository
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository

# Re-exported, so the interface layer can name the repositories without importing infrastructure
__all__ = ["PlayRepository", "SmartPlaylistRepository", "make_play_repository", "make_smart_playlist_repository"]


def make_smart_playlist_repository() -> SmartPlaylistRepository:
    return SmartPlaylistRepository(get_default_database())


def make_play_repository() -> PlayRepository:
    return PlayRepository(get_default_database())
