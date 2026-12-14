import logging

from nicegui import run, ui

from application.music_provider import MusicProvider, make_music_provider
from application.smart_playlists.sync import sync_smart_playlist
from domain.exceptions import AccountNotConnectedError
from domain.playlists.models import Playlist, TopTracksPeriod
from domain.smart_playlists.models import SmartPlaylist, SmartPlaylistRules, SourceKind, TrackSource
from infrastructure.spotify.exceptions import SPOTIFY_REQUEST_ERRORS
from infrastructure.storage.database import get_default_database
from infrastructure.storage.play_repository import PlayRepository
from infrastructure.storage.smart_playlist_repository import SmartPlaylistRepository
from interface.ui.layout import NiceGUIPage, page_header

logger = logging.getLogger(__name__)

SPOTIFY_PLAYLIST_URL: str = "https://open.spotify.com/playlist/{playlist_id}"
TOP_TRACKS_LABELS: dict[TopTracksPeriod, str] = {
    TopTracksPeriod.SHORT: "Top tracks, last 4 weeks",
    TopTracksPeriod.MEDIUM: "Top tracks, last 6 months",
    TopTracksPeriod.LONG: "Top tracks, last year",
}


def _get_source_key(source: TrackSource) -> str:
    return f"{source.kind}:{source.playlist_id or source.period or ''}"


HISTORY_SOURCES: list[TrackSource] = [
    TrackSource(kind=SourceKind.FORGOTTEN_FAVOURITES, label="Forgotten favourites: loved a year ago, not lately"),
    TrackSource(kind=SourceKind.NEW_DISCOVERIES, label="New discoveries: first played this month"),
]


def _build_source_options(playlists: list[Playlist], has_listening_history: bool) -> dict[str, TrackSource]:
    sources = [
        TrackSource(kind=SourceKind.SAVED_TRACKS, label="Liked Songs"),
        *(HISTORY_SOURCES if has_listening_history else []),
        *[
            TrackSource(kind=SourceKind.TOP_TRACKS, label=label, period=period)
            for period, label in TOP_TRACKS_LABELS.items()
        ],
        # TasteBud's own playlists are left out, so a smart playlist can't feed on itself
        *[
            TrackSource(kind=SourceKind.PLAYLIST, label=playlist.name, playlist_id=playlist.id)
            for playlist in playlists
            if not playlist.generated_by_tastebud
        ],
    ]
    return {_get_source_key(source): source for source in sources}


def _count_tracks(n_tracks: int | None) -> str:
    return f"{n_tracks} track" if n_tracks == 1 else f"{n_tracks} tracks"


def _describe_rules(rules: SmartPlaylistRules) -> str:
    parts = ["no duplicates" if rules.deduplicate else "duplicates kept"]
    if rules.max_n_tracks:
        parts.append(f"at most {rules.max_n_tracks} tracks")
    return ", ".join(parts)


def _describe_sync(smart_playlist: SmartPlaylist) -> str:
    if smart_playlist.last_synced_at is None:
        return "Not synced yet"
    synced_at_text = smart_playlist.last_synced_at.astimezone().strftime("%d %b %H:%M")
    if smart_playlist.last_sync_error:
        return f"Sync failed at {synced_at_text}"
    return f"{_count_tracks(smart_playlist.n_tracks)}, synced {synced_at_text}"


class SmartPlaylistsPage(NiceGUIPage):
    def __init__(
        self,
        repository: SmartPlaylistRepository | None = None,
        play_repository: PlayRepository | None = None,
    ):
        self.repository = repository or SmartPlaylistRepository(get_default_database())
        self.play_repository = play_repository or PlayRepository(get_default_database())
        self.user_id: str = ""
        self.provider: MusicProvider | None = None
        self.source_options: dict[str, TrackSource] = {}
        self.busy_smart_playlist_ids: set[int] = set()
        self.dialog_container: ui.element | None = None

    async def load_user(self, user_id: str) -> None:
        # Blur and Enter both fire, and reloading again would rebuild the list under an open dialog
        if user_id.strip() == self.user_id:
            return
        self.user_id = user_id.strip()
        self.provider = None
        if not self.user_id:
            self.smart_playlist_list.refresh()
            return
        try:
            self.provider = await run.io_bound(make_music_provider, self.user_id)
            playlists = await run.io_bound(self.provider.fetch_playlists)
        except AccountNotConnectedError:
            ui.notify(
                f'"{self.user_id}" has not connected Spotify yet. Connect via the Connect tab first.', type="warning"
            )
            playlists = []
        except SPOTIFY_REQUEST_ERRORS as e:
            logger.error("Loading playlists for %s failed: %s", self.user_id, e)
            ui.notify(f"Spotify did not answer: {e}", type="negative")
            playlists = []
        has_listening_history = bool(self.play_repository.count_plays(self.user_id))
        self.source_options = _build_source_options(playlists, has_listening_history=has_listening_history)
        self.smart_playlist_list.refresh()

    async def sync_now(self, smart_playlist: SmartPlaylist) -> None:
        if self.provider is None or smart_playlist.id is None:
            return
        self.busy_smart_playlist_ids.add(smart_playlist.id)
        self.smart_playlist_list.refresh()
        try:
            synced = await run.io_bound(
                sync_smart_playlist,
                smart_playlist,
                self.provider,
                self.repository,
                self.play_repository,
            )
            ui.notify(f"Synced {synced.name}: {_count_tracks(synced.n_tracks)}", type="positive")
        except SPOTIFY_REQUEST_ERRORS as e:
            logger.error("Syncing smart playlist %s failed: %s", smart_playlist.name, e)
            ui.notify(f"Sync failed: {e}", type="negative")
        finally:
            self.busy_smart_playlist_ids.discard(smart_playlist.id)
            self.smart_playlist_list.refresh()

    async def save(self, smart_playlist: SmartPlaylist, dialog: ui.dialog) -> None:
        saved = self.repository.save(smart_playlist)
        dialog.close()
        await self.sync_now(saved)

    def delete(self, smart_playlist: SmartPlaylist) -> None:
        if smart_playlist.id is not None:
            self.repository.delete(smart_playlist.id)
        ui.notify(f"Deleted {smart_playlist.name}. Its Spotify playlist stays, but no longer updates.")
        self.smart_playlist_list.refresh()

    def _get_dialog_container(self) -> ui.element:
        assert self.dialog_container is not None, "Create the page before opening a dialog"
        return self.dialog_container

    def open_editor(self, smart_playlist: SmartPlaylist | None = None) -> None:
        existing_sources = smart_playlist.sources if smart_playlist else []
        existing_keys = [_get_source_key(source) for source in existing_sources]
        # A source that is gone from Spotify stays selectable, so editing doesn't silently drop it
        options = {**dict(zip(existing_keys, existing_sources, strict=True)), **self.source_options}

        # Dialogs live outside the refreshable list, so a refresh can't delete one that is open
        with self._get_dialog_container(), ui.dialog() as dialog:
            self._build_editor(dialog, smart_playlist, options, existing_keys)
        dialog.open()

    def _build_editor(
        self,
        dialog: ui.dialog,
        smart_playlist: SmartPlaylist | None,
        options: dict[str, TrackSource],
        existing_keys: list[str],
    ) -> None:
        rules = smart_playlist.rules if smart_playlist else SmartPlaylistRules()
        with ui.card().classes("tb-card p-5 gap-4").style("min-width: min(32rem, 90vw);"):
            ui.label("Edit smart playlist" if smart_playlist else "New smart playlist").classes("tb-section-label")
            name_input = (
                ui.input("Name", value=smart_playlist.name if smart_playlist else "")
                .props("outlined dense")
                .classes("tb-input w-full")
            )
            sources_select = (
                ui.select(
                    {key: source.label for key, source in options.items()},
                    multiple=True,
                    value=existing_keys,
                    label="Sources, in the order you pick them",
                )
                .props("outlined dense use-chips")
                .classes("tb-input w-full")
            )
            deduplicate_switch = ui.switch("Leave out duplicates", value=rules.deduplicate)
            max_tracks_input = (
                ui.number("Maximum number of tracks (empty for no maximum)", value=rules.max_n_tracks, min=1, step=1)
                .props("outlined dense")
                .classes("tb-input w-full")
            )
            ui.label("TasteBud overwrites the Spotify playlist every few hours, so edits there get lost.").classes(
                "tb-hint"
            )

            async def submit() -> None:
                if not name_input.value or not sources_select.value:
                    ui.notify("Give it a name and at least one source", type="warning")
                    return
                max_n_tracks = int(max_tracks_input.value) if max_tracks_input.value else None
                updated = SmartPlaylist(
                    id=smart_playlist.id if smart_playlist else None,
                    user_id=self.user_id,
                    name=name_input.value,
                    sources=[options[key] for key in sources_select.value],
                    rules=SmartPlaylistRules(deduplicate=deduplicate_switch.value, max_n_tracks=max_n_tracks),
                    target_playlist_id=smart_playlist.target_playlist_id if smart_playlist else None,
                )
                await self.save(updated, dialog)

            with ui.row().classes("justify-end w-full gap-2"):
                ui.button("Cancel", on_click=dialog.close).props("flat").classes("tb-btn-quiet")
                ui.button("Save and sync", on_click=submit).classes("tb-btn")

    def confirm_delete(self, smart_playlist: SmartPlaylist) -> None:
        with self._get_dialog_container(), ui.dialog() as dialog, ui.card().classes("tb-card p-5 gap-4"):
            ui.label(f"Delete {smart_playlist.name}? The Spotify playlist stays, but stops updating.")
            with ui.row().classes("justify-end w-full gap-2"):
                ui.button("Cancel", on_click=dialog.close).props("flat").classes("tb-btn-quiet")
                ui.button("Delete", on_click=lambda: (dialog.close(), self.delete(smart_playlist))).classes("tb-btn")
        dialog.open()

    def _smart_playlist_card(self, smart_playlist: SmartPlaylist) -> None:
        is_busy = smart_playlist.id in self.busy_smart_playlist_ids
        with ui.column().classes("tb-card w-full p-4 gap-1"):
            with ui.row().classes("items-center justify-between w-full gap-2"):
                if smart_playlist.target_playlist_id:
                    url = SPOTIFY_PLAYLIST_URL.format(playlist_id=smart_playlist.target_playlist_id)
                    ui.link(smart_playlist.name, url, new_tab=True).classes("tb-link text-lg")
                else:
                    ui.label(smart_playlist.name).classes("text-lg")
                with ui.row().classes("items-center gap-1"):
                    if is_busy:
                        ui.spinner("audio", size="sm")
                    sync_button = ui.button("Sync now", on_click=lambda: self.sync_now(smart_playlist)).classes(
                        "tb-btn"
                    )
                    sync_button.set_enabled(not is_busy and self.provider is not None)
                    ui.button(icon="edit", on_click=lambda: self.open_editor(smart_playlist)).props(
                        "flat dense round"
                    ).classes("tb-btn-quiet")
                    ui.button(icon="delete", on_click=lambda: self.confirm_delete(smart_playlist)).props(
                        "flat dense round"
                    ).classes("tb-btn-quiet")
            ui.label(" + ".join(source.label for source in smart_playlist.sources)).classes("tb-hint")
            ui.label(f"{_describe_rules(smart_playlist.rules)}. {_describe_sync(smart_playlist)}").classes("tb-hint")
            if smart_playlist.last_sync_error:
                ui.label(smart_playlist.last_sync_error).classes("tb-error")

    @ui.refreshable_method
    def smart_playlist_list(self) -> None:
        if not self.user_id:
            ui.label("Enter a Spotify user ID to see their smart playlists.").classes("tb-hint")
            return
        smart_playlists = self.repository.list_for_user(self.user_id)
        with ui.row().classes("items-center gap-4"):
            new_button = ui.button("New smart playlist", on_click=lambda: self.open_editor()).classes("tb-btn")
            new_button.set_enabled(self.provider is not None)
        if not smart_playlists:
            ui.label("No smart playlists yet.").classes("tb-hint")
        for smart_playlist in smart_playlists:
            self._smart_playlist_card(smart_playlist)

    async def create_page(self) -> None:
        with ui.column().classes("tb-page gap-6"):
            with ui.column().classes("gap-0"):
                page_header(
                    "Smart playlists",
                    "Playlists that fill themselves from your playlists, Liked Songs, top tracks and listening "
                    "history. "
                    "TasteBud refreshes them every few hours.",
                )
            with ui.column().classes("tb-card w-full p-5 gap-4"):
                user_input = ui.input("Spotify user ID").props("outlined dense").classes("tb-input")
                user_input.on("blur", lambda: self.load_user(user_input.value))
                user_input.on("keydown.enter", lambda: self.load_user(user_input.value))
            with ui.column().classes("w-full gap-3"):
                self.smart_playlist_list()
            self.dialog_container = ui.element()
