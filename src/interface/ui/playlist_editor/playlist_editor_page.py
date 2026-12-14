import logging
from collections.abc import Callable

from nicegui import run, ui

from application.music_provider import MusicProvider, make_music_provider
from application.playlist_editor import PlaylistChangedError, PlaylistEditor, PlaylistHasLocalTracksError
from domain.exceptions import AccountNotConnectedError
from domain.playlists.edits import SortKey, remove_positions, select_positions, sort_tracks
from domain.playlists.models import Playlist, Track
from domain.smart_playlists.rules import deduplicate_tracks
from infrastructure.spotify.exceptions import SPOTIFY_REQUEST_ERRORS
from interface.ui.layout import NiceGUIPage, page_header

logger = logging.getLogger(__name__)

EDIT_ERRORS: tuple[type[Exception], ...] = (PlaylistChangedError, PlaylistHasLocalTracksError, *SPOTIFY_REQUEST_ERRORS)
TRACK_COLUMNS: list[dict] = [
    {"name": "number", "label": "#", "field": "number", "align": "left"},
    {"name": "name", "label": "Title", "field": "name", "align": "left", "sortable": True},
    {"name": "artists", "label": "Artists", "field": "artists", "align": "left", "sortable": True},
    {"name": "album", "label": "Album", "field": "album", "align": "left", "sortable": True},
    {"name": "duration", "label": "Length", "field": "duration", "align": "right"},
]
SORT_KEY_LABELS: dict[SortKey, str] = {
    SortKey.NAME: "Title",
    SortKey.ARTIST: "Artist",
    SortKey.ALBUM: "Album",
    SortKey.DURATION: "Length",
}


def _format_duration(duration_ms: int | None) -> str:
    if duration_ms is None:
        return ""
    minutes, seconds = divmod(duration_ms // 1000, 60)
    return f"{minutes}:{seconds:02d}"


def _track_to_row(position: int, track: Track) -> dict:
    return {
        "position": position,
        "number": position + 1,
        "name": track.name or track.uri,
        "artists": track.artists_text,
        "album": track.album_name,
        "duration": _format_duration(track.duration_ms),
    }


class PlaylistEditorPage(NiceGUIPage):
    def __init__(self):
        self.user_id: str = ""
        self.provider: MusicProvider | None = None
        self.playlists: dict[str, Playlist] = {}
        self.playlist_id: str | None = None
        self.tracks: list[Track] = []
        # Track lists before each edit of the open playlist, newest last
        self.undo_stack: list[list[Track]] = []
        self.target_playlist_id: str | None = None
        self.sort_key: SortKey = SortKey.ARTIST
        self.busy: bool = False
        self.track_table: ui.table | None = None

    @property
    def selected_positions(self) -> set[int]:
        return {row["position"] for row in self._get_track_table().selected}

    @property
    def selection_text(self) -> str:
        if self.track_table is None or not self.tracks:
            return ""
        return f"{len(self.track_table.selected)} of {len(self.tracks)} selected"

    def _get_track_table(self) -> ui.table:
        assert self.track_table is not None, "Create the page before using the track table"
        return self.track_table

    async def load_user(self, user_id: str) -> None:
        if user_id.strip() == self.user_id:
            return
        self.user_id = user_id.strip()
        self.provider = None
        self.playlists = {}
        if self.user_id:
            try:
                self.provider = await run.io_bound(make_music_provider, self.user_id)
                playlists = await run.io_bound(self.provider.fetch_playlists)
                self.playlists = {playlist.id: playlist for playlist in playlists}
            except AccountNotConnectedError:
                ui.notify(
                    f'"{self.user_id}" has not connected Spotify yet. Connect via the Connect tab.', type="warning"
                )
            except SPOTIFY_REQUEST_ERRORS as e:
                logger.error("Loading playlists for %s failed: %s", self.user_id, e)
                ui.notify(f"Spotify did not answer: {e}", type="negative")
        options = {playlist_id: playlist.name for playlist_id, playlist in self.playlists.items()}
        self.playlist_select.set_options(options, value=None)
        self.target_select.set_options(options, value=None)
        await self.open_playlist(None)

    async def open_playlist(self, playlist_id: str | None) -> None:
        self.playlist_id = playlist_id
        self.undo_stack.clear()
        self.tracks = []
        if playlist_id and self.provider:
            try:
                self.tracks = await run.io_bound(self.provider.fetch_playlist_tracks, playlist_id)
            except SPOTIFY_REQUEST_ERRORS as e:
                ui.notify(f"Could not load the playlist: {e}", type="negative")
            if self.playlists[playlist_id].generated_by_tastebud:
                ui.notify("TasteBud made this playlist. If it is a smart playlist, its next sync undoes your edits.")
        self._show_tracks()

    def _show_tracks(self) -> None:
        track_table = self._get_track_table()
        track_table.rows = [_track_to_row(position, track) for position, track in enumerate(self.tracks)]
        track_table.selected = []
        track_table.update()

    async def _apply(
        self,
        describe: str,
        edit: Callable[[PlaylistEditor], None],
        new_tracks: list[Track],
        record_undo: bool = True,
    ) -> bool:
        if self.provider is None or self.playlist_id is None or self.busy:
            return False
        self.busy = True
        try:
            await run.io_bound(edit, PlaylistEditor(self.provider))
        except EDIT_ERRORS as e:
            logger.warning("Editing playlist %s failed: %s", self.playlist_id, e)
            ui.notify(str(e), type="negative", multi_line=True, timeout=8000)
            return False
        finally:
            self.busy = False
        if record_undo:
            self.undo_stack.append(self.tracks)
        self.tracks = new_tracks
        self._show_tracks()
        ui.notify(describe, type="positive")
        return True

    async def save_tracks(self, describe: str, new_tracks: list[Track], record_undo: bool = True) -> bool:
        playlist_id, loaded_tracks = self.playlist_id or "", self.tracks
        return await self._apply(
            describe,
            lambda editor: editor.save(playlist_id, loaded_tracks=loaded_tracks, new_tracks=new_tracks),
            new_tracks,
            record_undo=record_undo,
        )

    async def remove_selected(self) -> None:
        positions = self.selected_positions
        await self.save_tracks(f"Removed {len(positions)} tracks", remove_positions(self.tracks, positions))

    async def remove_duplicates(self) -> None:
        new_tracks = deduplicate_tracks(self.tracks)
        if len(new_tracks) == len(self.tracks):
            ui.notify("No duplicates found")
            return
        await self.save_tracks(f"Removed {len(self.tracks) - len(new_tracks)} duplicates", new_tracks)

    async def sort(self, descending: bool) -> None:
        new_tracks = sort_tracks(self.tracks, self.sort_key, descending=descending)
        await self.save_tracks(f"Sorted by {SORT_KEY_LABELS[self.sort_key].lower()}", new_tracks)

    async def copy_selected(self) -> None:
        if self.provider is None or not self.target_playlist_id:
            ui.notify("Pick a playlist to copy to", type="warning")
            return
        selected_tracks = select_positions(self.tracks, self.selected_positions)
        target_name = self.playlists[self.target_playlist_id].name
        try:
            await run.io_bound(PlaylistEditor(self.provider).copy_tracks, self.target_playlist_id, selected_tracks)
        except SPOTIFY_REQUEST_ERRORS as e:
            ui.notify(f"Copying failed: {e}", type="negative")
            return
        ui.notify(f"Copied {len(selected_tracks)} tracks to {target_name}", type="positive")

    async def move_selected(self) -> None:
        if not self.target_playlist_id or self.target_playlist_id == self.playlist_id:
            ui.notify("Pick another playlist to move to", type="warning")
            return
        positions = self.selected_positions
        playlist_id, target_playlist_id, loaded_tracks = self.playlist_id or "", self.target_playlist_id, self.tracks
        remaining_tracks = remove_positions(loaded_tracks, positions)
        moved_tracks = select_positions(loaded_tracks, positions)
        await self._apply(
            f"Moved {len(moved_tracks)} tracks to {self.playlists[target_playlist_id].name}",
            lambda editor: editor.move_tracks(
                playlist_id,
                loaded_tracks=loaded_tracks,
                remaining_tracks=remaining_tracks,
                moved_tracks=moved_tracks,
                target_playlist_id=target_playlist_id,
            ),
            remaining_tracks,
        )
        # Undoing a move would only restore this playlist and leave the copies behind, so it is not offered
        self.undo_stack.clear()

    async def undo(self) -> None:
        if not self.undo_stack:
            return
        if await self.save_tracks("Undid the last change", self.undo_stack[-1], record_undo=False):
            self.undo_stack.pop()

    async def create_page(self) -> None:
        with ui.column().classes("tb-page gap-6"):
            with ui.column().classes("gap-0"):
                page_header(
                    "Playlist editor",
                    "Select tracks and remove, copy or move them in one go, or tidy a whole playlist.",
                )
            with ui.column().classes("tb-card w-full p-5 gap-4"):
                with ui.row().classes("items-center gap-4 flex-wrap"):
                    user_input = ui.input("Spotify user ID").props("outlined dense").classes("tb-input")
                    user_input.on("blur", lambda: self.load_user(user_input.value))
                    user_input.on("keydown.enter", lambda: self.load_user(user_input.value))
                    self.playlist_select = (
                        ui.select({}, label="Playlist", on_change=lambda e: self.open_playlist(e.value))
                        .props("outlined dense")
                        .classes("tb-input")
                        .style("min-width: 18rem;")
                    )
                    search_input = ui.input("Search tracks").props("outlined dense clearable").classes("tb-input")

            with ui.row().classes("items-center gap-3 flex-wrap w-full"):
                ui.label().bind_text_from(self, "selection_text").classes("tb-hint")
                ui.button("Remove selected", on_click=self.remove_selected).classes("tb-btn")
                self.target_select = (
                    ui.select({}, label="Copy or move to")
                    .bind_value(self, "target_playlist_id")
                    .props("outlined dense")
                    .classes("tb-input")
                    .style("min-width: 14rem;")
                )
                ui.button("Copy", on_click=self.copy_selected).props("outline").classes("tb-btn-quiet")
                ui.button("Move", on_click=self.move_selected).props("outline").classes("tb-btn-quiet")
                ui.separator().props("vertical")
                ui.button("Remove duplicates", on_click=self.remove_duplicates).props("outline").classes("tb-btn-quiet")
                (
                    ui.select(dict(SORT_KEY_LABELS.items()), label="Sort by")
                    .bind_value(self, "sort_key")
                    .props("outlined dense")
                    .classes("tb-input")
                    .style("min-width: 8rem;")
                )
                ui.button(icon="arrow_upward", on_click=lambda: self.sort(descending=False)).props(
                    "flat dense round"
                ).classes("tb-btn-quiet").tooltip("Sort A to Z, shortest first")
                ui.button(icon="arrow_downward", on_click=lambda: self.sort(descending=True)).props(
                    "flat dense round"
                ).classes("tb-btn-quiet").tooltip("Sort Z to A, longest first")
                ui.button("Undo", icon="undo", on_click=self.undo).props("flat").classes(
                    "tb-btn-quiet"
                ).bind_enabled_from(self, "undo_stack", backward=bool)
                ui.spinner("audio", size="sm").bind_visibility_from(self, "busy")

            track_table = ui.table(
                columns=TRACK_COLUMNS,
                rows=[],
                row_key="position",
                selection="multiple",
                pagination=100,
            ).classes("tb-table w-full")
            track_table.bind_filter_from(search_input, "value")
            track_table.add_slot("no-data", '<div class="tb-hint q-pa-md">Pick a playlist to see its tracks.</div>')
            self.track_table = track_table
