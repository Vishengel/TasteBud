import argparse
import logging
from pathlib import Path

from application.listening_history.spotify_import import import_spotify_export
from infrastructure.storage.database import get_default_database
from infrastructure.storage.play_repository import PlayRepository


def get_args():
    parser = argparse.ArgumentParser(description="Import Spotify's extended streaming history into TasteBud")
    parser.add_argument("--export_dir", type=Path, required=True, help="Folder with Streaming_History_Audio_*.json")
    parser.add_argument("--user_id", type=str, required=True, help="Spotify user ID the plays belong to")
    return parser.parse_args()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s,%(msecs)03d %(levelname)-1s [%(filename)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    args = get_args()
    import_spotify_export(args.export_dir, args.user_id, PlayRepository(get_default_database()))
