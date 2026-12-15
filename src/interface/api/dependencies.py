from application.music_provider import MusicProvider, make_music_provider


def get_music_provider(user_id: str) -> MusicProvider:
    # Raises AccountNotConnectedError, which the app factory maps to 401. Tests override this dependency
    return make_music_provider(user_id)
