import logging
from datetime import date

from nicegui import run, ui

from application.music_provider import PROVIDER_REQUEST_ERRORS, MusicProvider, make_music_provider
from application.tracklist_import import TracklistMatch, create_playlist_from_tracks, match_tracklist
from domain.exceptions import AccountNotConnectedError
from domain.playlists.tracklist import parse_tracklist
from interface.ui.layout import NiceGUIPage, page_header

logger = logging.getLogger(__name__)

TRACKLIST_PLACEHOLDER: str = "01. Bicep - Glue\n02. Fred again.. & Four Tet - Baby again..\n[12:30] ID - ID"
MATCH_COLUMNS: list[dict] = [
    {"name": "track", "label": "Found on Spotify", "field": "track", "align": "left"},
    {"name": "line", "label": "Tracklist line", "field": "line", "align": "left"},
]


def _match_to_row(position: int, match: TracklistMatch) -> dict:
    return {
        "position": position,
        "track": f"{match.track.name} \u2014 {match.track.artists_text}" if match.track else "",
        "line": match.entry.line,
    }


class TracklistImportPage(NiceGUIPage):
    def __init__(self):
        self.user_id: str = ""
        self.provider: MusicProvider | None = None
        self.tracklist_text: str = ""
        self.playlist_name: str = f"Tracklist {date.today():%d-%m-%Y}"
        self.matches: list[TracklistMatch] = []
        self.missing_lines: list[str] = []
        self.n_lines: int = 0
        self.busy: bool = False
        self.match_table: ui.table | None = None
        self.missing_column: ui.column | None = None
        self.result_column: ui.column | None = None

    @property
    def summary_text(self) -> str:
        if not self.n_lines:
            return ""
        n_found = sum(match.track is not None for match in self.matches)
        return f"Found {n_found} of {self.n_lines} lines on Spotify"

    def _get_match_table(self) -> ui.table:
        assert self.match_table is not None, "Create the page before using the match table"
        return self.match_table

    async def load_user(self, user_id: str) -> None:
        if user_id.strip() == self.user_id:
            return
        self.user_id = user_id.strip()
        self.provider = None
        if not self.user_id:
            return
        try:
            self.provider = await run.io_bound(make_music_provider, self.user_id)
        except AccountNotConnectedError:
            ui.notify(f'"{self.user_id}" has not connected Spotify yet. Connect via the Connect tab.', type="warning")

    async def find_tracks(self) -> None:
        if self.provider is None:
            ui.notify("Fill in a connected Spotify user ID first", type="warning")
            return
        parsed_tracklist = parse_tracklist(self.tracklist_text)
        if not parsed_tracklist.entries:
            ui.notify('No "artist - title" lines found', type="warning")
            return
        self.busy = True
        try:
            self.matches = await run.io_bound(match_tracklist, self.provider, parsed_tracklist.entries)
        except PROVIDER_REQUEST_ERRORS as e:
            logger.error("Matching a tracklist for %s failed: %s", self.user_id, e)
            ui.notify(f"Spotify did not answer: {e}", type="negative")
            return
        finally:
            self.busy = False
        unmatched_lines = [match.entry.line for match in self.matches if match.track is None]
        self.missing_lines = parsed_tracklist.unparsed_lines + unmatched_lines
        self.n_lines = len(parsed_tracklist.entries) + len(parsed_tracklist.unparsed_lines)
        self._show_matches()

    def _show_matches(self) -> None:
        match_table = self._get_match_table()
        found_rows = [_match_to_row(position, match) for position, match in enumerate(self.matches) if match.track]
        match_table.rows = found_rows
        # Everything found goes in by default; the user unticks a wrong version
        match_table.selected = list(found_rows)
        match_table.update()

        assert self.missing_column is not None, "Create the page before showing matches"
        self.missing_column.clear()
        with self.missing_column:
            if self.missing_lines:
                ui.label("Not found, or not an artist - title line").classes("tb-section-label")
                for line in self.missing_lines:
                    ui.label(line).classes("tb-hint")
        assert self.result_column is not None, "Create the page before showing matches"
        self.result_column.clear()

    async def create_playlist(self) -> None:
        if self.provider is None or self.busy:
            return
        selected_positions = {row["position"] for row in self._get_match_table().selected}
        tracks = [
            match.track for position, match in enumerate(self.matches) if match.track and position in selected_positions
        ]
        if not tracks:
            ui.notify("Tick at least one found track", type="warning")
            return
        name = self.playlist_name.strip() or "Tracklist"
        self.busy = True
        try:
            playlist = await run.io_bound(create_playlist_from_tracks, self.provider, name, tracks)
        except PROVIDER_REQUEST_ERRORS as e:
            logger.error("Creating a tracklist playlist for %s failed: %s", self.user_id, e)
            ui.notify(f"Creating the playlist failed: {e}", type="negative")
            return
        finally:
            self.busy = False
        ui.notify(f"Created {playlist.name}", type="positive")
        assert self.result_column is not None, "Create the page before creating a playlist"
        self.result_column.clear()
        with self.result_column:
            ui.link(f"Open {playlist.name} in Spotify", playlist.external_url, new_tab=True).classes("tb-link")

    async def create_page(self) -> None:
        with ui.column().classes("tb-page gap-6"):
            with ui.column().classes("gap-0"):
                page_header(
                    "Tracklist",
                    "Paste a tracklist, one artist - title per line, and turn it into a Spotify playlist.",
                )
            with ui.column().classes("tb-card w-full p-5 gap-4"):
                user_input = ui.input("Spotify user ID").props("outlined dense").classes("tb-input")
                user_input.on("blur", lambda: self.load_user(user_input.value))
                user_input.on("keydown.enter", lambda: self.load_user(user_input.value))
                (
                    ui.textarea("Tracklist", placeholder=TRACKLIST_PLACEHOLDER)
                    .bind_value(self, "tracklist_text")
                    .props("outlined autogrow")
                    .classes("tb-input w-full")
                )
                with ui.row().classes("items-center gap-3"):
                    ui.button("Find on Spotify", on_click=self.find_tracks).classes("tb-btn")
                    ui.spinner("audio", size="sm").bind_visibility_from(self, "busy")
                    ui.label().bind_text_from(self, "summary_text").classes("tb-hint")

            match_table = (
                ui.table(
                    columns=MATCH_COLUMNS,
                    rows=[],
                    row_key="position",
                    selection="multiple",
                    pagination=100,
                )
                .props("wrap-cells")
                .classes("tb-table w-full")
            )
            match_table.add_slot("no-data", '<div class="tb-hint q-pa-md">Found tracks show up here.</div>')
            self.match_table = match_table
            self.missing_column = ui.column().classes("gap-1")

            with ui.row().classes("items-center gap-3 flex-wrap"):
                (
                    ui.input("Playlist name")
                    .bind_value(self, "playlist_name")
                    .props("outlined dense")
                    .classes("tb-input")
                    .style("min-width: 18rem;")
                )
                ui.button("Create playlist", on_click=self.create_playlist).classes("tb-btn")
            self.result_column = ui.column()
