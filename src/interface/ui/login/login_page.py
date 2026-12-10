from nicegui import ui

from infrastructure.spotify.auth import make_spotify_oauth
from interface.ui.layout import NiceGUIPage, page_header


class LoginPage(NiceGUIPage):
    def __init__(self, error: str | None = None):
        self.error = error
        self.user_id_input: ui.input | None = None

    def _connect(self):
        user_id = (self.user_id_input.value or "").strip()
        if not user_id:
            ui.notify("Enter your Spotify user ID", type="negative")
            return
        url = make_spotify_oauth(user_id, state=user_id).get_authorize_url()
        ui.navigate.to(url)

    async def create_page(self):
        with ui.column().classes("tb-page tb-page-narrow gap-6"):
            with ui.column().classes("gap-0"):
                page_header(
                    "Connect Spotify",
                    "TasteBud needs your Spotify account to read your top tracks and make playlists for you. "
                    "You do this once; Spotify asks you to approve it.",
                )

            with ui.column().classes("tb-card w-full p-5 gap-4"):
                if self.error == "auth_failed":
                    ui.label("Spotify did not approve the connection. Try again.").classes("tb-error")
                elif self.error == "wrong_account":
                    ui.label(
                        "You approved a different Spotify account than the user ID you entered. "
                        "Find your user ID under Spotify > Account > Edit profile and try again."
                    ).classes("tb-error")
                elif self.error == "cancelled":
                    ui.label("You cancelled the Spotify login.").classes("tb-hint")

                self.user_id_input = (
                    ui.input("Spotify user ID")
                    .props("outlined dense")
                    .on("keydown.enter", self._connect)
                    .classes("tb-input w-full")
                )
                ui.label("Your user ID is under Spotify > Account > Edit profile.").classes("tb-hint")
                ui.button("Connect with Spotify", on_click=self._connect).classes("tb-btn w-full")
