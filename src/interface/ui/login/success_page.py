import logging

from nicegui import ui

from infrastructure.spotify.client import SpotifyClient
from interface.ui.layout import NiceGUIPage, page_header

logger = logging.getLogger(__name__)


class SuccessPage(NiceGUIPage):
    def __init__(self, user_id: str):
        self.user_id = user_id

    async def create_page(self):
        display_name: str | None = None
        try:
            client = SpotifyClient(user_id=self.user_id)
            profile = client.fetch_current_user()
            if profile["id"] != self.user_id:
                raise ValueError(f"Token mismatch: expected {self.user_id!r}, got {profile['id']!r}")
            display_name = profile.get("display_name") or self.user_id
        except Exception:
            logger.warning("Could not fetch Spotify display name for user_id=%s", self.user_id, exc_info=True)

        with ui.column().classes("tb-page tb-page-narrow gap-6"):
            with ui.column().classes("gap-0"):
                page_header(
                    "You're connected",
                    f"Spotify account {display_name or self.user_id} is linked to TasteBud.",
                )
            with ui.column().classes("tb-card w-full p-5 gap-3"):
                ui.label("Tell whoever makes the blend your Spotify user ID, then they can add you.").classes("tb-hint")
                with ui.row().classes("gap-4"):
                    ui.link("Make a blend", "/blend").classes("tb-link")
                    ui.link("See your playlists", "/playlist-manager").classes("tb-link")
