from nicegui import ui

from infrastructure.spotify.auth import make_spotify_oauth
from interface.ui.layout import NiceGUIPage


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
        with ui.column().classes("items-center w-full mt-10 gap-6"):
            with ui.card().classes("tb-card w-full max-w-md p-6 gap-4"):
                ui.label("Connect Spotify").style("color: var(--accent); font-size: 1.5rem; font-weight: 700;")
                ui.label(
                    "Enter your Spotify user ID to authorise TasteBud. "
                    "You'll be redirected to Spotify to approve access."
                ).style("color: var(--muted); font-size: 0.9rem;")

                if self.error == "auth_failed":
                    ui.label("Authentication failed. Please try again.").style("color: #f87171;")
                elif self.error == "wrong_account":
                    ui.label(
                        "The Spotify account you logged in with does not match the user ID you entered. "
                        "Check your user ID under Spotify > Account and try again."
                    ).style("color: #f87171;")
                elif self.error == "cancelled":
                    ui.label("You cancelled the Spotify login.").style("color: var(--muted);")

                self.user_id_input = ui.input("Spotify user ID").props("outlined").classes("tb-input w-full")
                ui.button("Connect with Spotify", on_click=self._connect).classes("tb-btn w-full mt-2")
