from functools import partial

from nicegui import run, ui
from nicegui.events import GenericEventArguments

from application.playlist_manager.playlist_manager import PlaylistManager
from application.playlist_manager.service import make_playlist_manager
from domain.exceptions import AccountNotConnectedError
from domain.playlists.models import Playlist
from interface.ui.layout import NiceGUIPage, page_header
from interface.ui.playlist_manager.components.playlists_table import PlaylistTable


def _playlist_to_row(idx: int, playlist: Playlist):
    return {
        "idx": idx,
        "playlist_name": playlist.name,
        "n_tracks": playlist.n_tracks,
        "owner": playlist.owner_id,
        "url": playlist.external_url,
        "_playlist_object": playlist.model_dump(),
        "_selected": False,
    }


def _get_table_rows(playlists: list[Playlist], return_tastebud_playlists: bool = False):
    filtered_playlists = [pl for pl in playlists if pl.generated_by_tastebud == return_tastebud_playlists]
    return [_playlist_to_row(idx, pl) for idx, pl in enumerate(filtered_playlists, start=1)]


class PlaylistsPage(NiceGUIPage):
    def __init__(self):
        self.user_id: str | None = None
        self.selected: list[Playlist] = []
        self.main_table: PlaylistTable | None = None
        self.combined_playlist_table: PlaylistTable | None = None
        self._playlist_manager: PlaylistManager | None = None
        self.combined_playlist_name: str = ""
        self.combining: bool = False

    def _get_manager(self) -> PlaylistManager:
        assert self._playlist_manager is not None, "Load playlists for a user before using the manager"
        return self._playlist_manager

    async def load_playlists(self) -> list[Playlist]:
        assert self.user_id
        try:
            # Building the manager already fetches playlists from Spotify, so both calls run in a thread
            self._playlist_manager = await run.io_bound(make_playlist_manager, self.user_id)
        except AccountNotConnectedError:
            ui.notify(
                f'"{self.user_id}" has not connected Spotify yet. Connect via the Connect tab first.',
                type="warning",
                timeout=5000,
            )
            return []
        return await run.io_bound(self._playlist_manager.get_all_playlists_for_user_id, self.user_id)

    async def update_playlists(self, e: GenericEventArguments):
        self.user_id = e.sender.value
        if self.user_id:
            playlists = await self.load_playlists()
            self.main_table.set_rows(_get_table_rows(playlists, return_tastebud_playlists=False))
            self.combined_playlist_table.set_rows(_get_table_rows(playlists, return_tastebud_playlists=True))

    def on_select_changed(self, e: GenericEventArguments):
        pl_dict = e.args["_playlist_object"]
        playlist = Playlist.model_validate(pl_dict)
        if e.args["_selected"]:
            self.selected.append(playlist)
        else:
            self.selected.remove(playlist)

    @property
    def can_combine(self) -> bool:
        return len(self.selected) >= 2 and not self.combining

    @property
    def combine_button_text(self) -> str:
        return f"Combine {len(self.selected)} playlists" if len(self.selected) >= 2 else "Select 2 or more to combine"

    async def combine(self):
        assert self.user_id
        self.combining = True
        try:
            # Spotify calls block, so they run in a thread to keep the page responsive
            create_combined_playlist = partial(
                self._get_manager().create_combined_playlist,
                user_id=self.user_id,
                playlist_ids=[playlist.id for playlist in self.selected],
                combined_playlist_name=self.combined_playlist_name or None,
            )
            result = await run.io_bound(create_combined_playlist)
        finally:
            self.combining = False
        self.selected.clear()

        for row in self.main_table.rows:
            row["_selected"] = False
        self.main_table.update()

        self.combined_playlist_table.rows.append(_playlist_to_row(len(self.combined_playlist_table.rows) + 1, result))
        self.combined_playlist_table.update()
        ui.notify(f"Created {result.name}", type="positive")

    async def create_page(self):
        with ui.column().classes("tb-page gap-6"):
            with ui.column().classes("gap-0"):
                page_header(
                    "Playlists",
                    "Combine playlists into one. "
                    "Playlists TasteBud made are listed on the right, so you can find them again.",
                )

            with ui.column().classes("tb-card w-full p-5 gap-4"):
                with ui.row().classes("items-center gap-4 flex-wrap"):
                    (
                        ui.input("Spotify user ID")
                        .props("outlined dense")
                        .on("blur", self.update_playlists)
                        .on("keydown.enter", self.update_playlists)
                        .classes("tb-input")
                    )
                    ui.switch(
                        "Only playlists they own",
                        on_change=lambda e: self.main_table.filter_by_owner(e.value, self.user_id),
                    )
                with ui.row().classes("items-center gap-4 flex-wrap"):
                    (
                        ui.input("Name for the combined playlist", placeholder="Combined Playlist <date>")
                        .props("outlined dense")
                        .bind_value(self, "combined_playlist_name")
                        .classes("tb-input")
                        .style("min-width: 20rem;")
                    )
                    (
                        ui.button(on_click=self.combine)
                        .classes("tb-btn")
                        .bind_text_from(self, "combine_button_text")
                        .bind_enabled_from(self, "can_combine")
                    )
                    ui.spinner("audio", size="sm").bind_visibility_from(self, "combining")

            with ui.row().classes("w-full gap-6 items-start").style("flex-wrap: wrap;"):
                with ui.column().classes("gap-2").style("flex: 2 1 28rem; min-width: 0;"):
                    ui.label("Their playlists").classes("tb-section-label")
                    self.main_table = PlaylistTable([], self.on_select_changed)
                    self.main_table.table.classes("tb-table w-full").style("max-height: 65vh; overflow-y: auto;")

                with ui.column().classes("gap-2").style("flex: 1 1 18rem; min-width: 0;"):
                    ui.label("Made by TasteBud").classes("tb-section-label")
                    self.combined_playlist_table = PlaylistTable([], self.on_select_changed)
                    self.combined_playlist_table.table.classes("tb-table w-full").style(
                        "max-height: 65vh; overflow-y: auto;"
                    )
