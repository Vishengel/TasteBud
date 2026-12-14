from infrastructure.storage.database import get_default_database
from infrastructure.storage.play_repository import PlayRepository
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository


def make_smart_playlist_repository() -> SmartPlaylistRepository:
    return SmartPlaylistRepository(get_default_database())


def make_play_repository() -> PlayRepository:
    return PlayRepository(get_default_database())
