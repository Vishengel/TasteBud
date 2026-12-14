import argparse
import logging

from application.listening_history.lastfm_sync import sync_lastfm_plays
from infrastructure.lastfm.client import LastFMClient
from infrastructure.storage.database import get_default_database
from infrastructure.storage.play_repository import PlayRepository


def get_args():
    parser = argparse.ArgumentParser(description="Link a LastFM account to a TasteBud user and import its scrobbles")
    parser.add_argument("--user_id", type=str, required=True, help="Spotify user ID the plays belong to")
    parser.add_argument("--lastfm_username", type=str, required=True)
    return parser.parse_args()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s,%(msecs)03d %(levelname)-1s [%(filename)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    args = get_args()
    repository = PlayRepository(get_default_database())
    # Linked first, so the background job keeps the plays up to date from now on
    repository.link_lastfm_account(args.user_id, args.lastfm_username)
    lastfm_client = LastFMClient.from_config()
    sync_lastfm_plays(args.user_id, args.lastfm_username, lastfm_client.fetch_recent_plays, repository)
