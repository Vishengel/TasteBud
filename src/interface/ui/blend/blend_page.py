from datetime import datetime

from nicegui import run, ui
from spotipy import SpotifyException

from application.blend.adapter_factory import make_adapter
from application.blend.blend_engine import BlendAdapter, BlendEngine, build_blend_description
from domain.blend.models import BlendConfig, BlendResult, Platform, ScoredTrack
from domain.exceptions import AccountNotConnectedError
from domain.playlists.models import Playlist
from interface.ui.layout import NiceGUIPage, page_header


def _create_blend_playlist(
    adapters: list[BlendAdapter], user_ids: list[str], config: BlendConfig
) -> tuple[BlendResult, Playlist]:
    blend = BlendEngine(adapters).create_blend(user_ids, config)
    playlist = adapters[0].create_playlist(
        user_id=user_ids[0],
        name=config.playlist_name,
        track_uris=[track.uri for track in blend.tracks],
        description=build_blend_description(user_ids, config),
    )
    return blend, playlist


def _stat_chip(text: str) -> None:
    ui.label(text).classes("tb-chip")


def _track_row(position: int, track: ScoredTrack, is_shared: bool) -> None:
    with ui.row().classes("w-full items-center gap-3 no-wrap"):
        ui.label(str(position)).style("color: var(--muted); width: 1.5rem; text-align: right; font-size: 0.8rem;")
        with ui.column().classes("gap-0").style("min-width: 0; flex: 1;"):
            ui.label(track.name or track.uri).classes("ellipsis").style("color: var(--text);")
            ui.label(", ".join(track.artist_names)).classes("ellipsis").style("color: var(--muted); font-size: 0.8rem;")
        if is_shared:
            ui.label("shared").classes("tb-chip")


def _default_playlist_name(user_ids: list[str]) -> str:
    date = datetime.today().strftime("%Y-%m-%d")
    return f"[BLEND] {' + '.join(user_ids)} {date}"


class BlendPage(NiceGUIPage):
    def __init__(self):
        self.initiator_user_id: str = ""
        self.participant_inputs: list[ui.input] = []
        self.playlist_name_input: ui.input | None = None
        self.target_size_slider: ui.slider | None = None
        self.result_card: ui.column | None = None
        self.blending: bool = False

    def _get_all_user_ids(self) -> list[str]:
        participants = [inp.value for inp in self.participant_inputs if inp.value.strip()]
        return [self.initiator_user_id, *participants]

    async def _run_blend(self):
        all_user_ids = self._get_all_user_ids()
        if len(all_user_ids) < 2:
            ui.notify("Need at least 2 users", type="negative")
            return

        playlist_name = self.playlist_name_input.value or _default_playlist_name(all_user_ids)
        target_size = int(self.target_size_slider.value)
        config = BlendConfig(playlist_name=playlist_name, target_size=target_size)

        adapters: list[BlendAdapter] = []
        missing_user_ids: list[str] = []
        for user_id in all_user_ids:
            try:
                adapters.append(make_adapter(user_id, Platform.SPOTIFY))
            except AccountNotConnectedError:
                missing_user_ids.append(user_id)
        if missing_user_ids:
            ui.notify(f"Not connected: {', '.join(missing_user_ids)}. Ask them to visit /login first", type="negative")
            return

        self.blending = True
        try:
            # Spotify calls block, so they run in a thread to keep the page responsive
            blend, playlist = await run.io_bound(_create_blend_playlist, adapters, all_user_ids, config)
        except SpotifyException as exc:
            ui.notify(f"Blend failed: {exc.msg}", type="negative")
            return
        finally:
            self.blending = False

        if self.result_card is not None:
            self._show_result(blend, playlist)

    def _show_result(self, blend: BlendResult, playlist: Playlist) -> None:
        assert self.result_card is not None
        self.result_card.clear()
        n_tracks_per_contributor = blend.get_n_tracks_per_contributor()

        with self.result_card:
            ui.label(playlist.name).style("font-size: 1.1rem; font-weight: 600;")
            ui.link("Open on Spotify", playlist.external_url, new_tab=True).classes("tb-link")

            with ui.row().classes("w-full gap-2 flex-wrap"):
                _stat_chip(f"{len(blend.tracks)} tracks")
                _stat_chip(f"{len(blend.shared_tracks)} shared")
                for user_id, n_user_tracks in n_tracks_per_contributor.items():
                    _stat_chip(f"{user_id}: {n_user_tracks}")
                if blend.n_expansion_tracks:
                    _stat_chip(f"{blend.n_expansion_tracks} from shared artists")

            with ui.column().classes("w-full gap-1").style("max-height: 24rem; overflow-y: auto;"):
                for position, track in enumerate(blend.tracks, start=1):
                    _track_row(position, track, is_shared=len(track.contributor_ids) > 1)
        self.result_card.set_visibility(True)

    async def create_page(self):
        with ui.column().classes("tb-page gap-6"):
            with ui.column().classes("gap-0"):
                page_header(
                    "Blend",
                    "Make one playlist from the top tracks of two or more people. "
                    "Everyone connects their Spotify account once on the Connect page.",
                )

            with ui.row().classes("w-full gap-6 items-start").style("flex-wrap: wrap;"):
                with ui.column().classes("tb-card p-5 gap-4").style("flex: 1 1 22rem; max-width: 32rem;"):
                    ui.label("Who is in the blend").classes("tb-section-label")
                    initiator_input = (
                        ui.input("Your Spotify user ID").props("outlined dense").classes("tb-input w-full")
                    )
                    initiator_input.on("change", lambda e: setattr(self, "initiator_user_id", e.sender.value))

                    participant_container = ui.column().classes("w-full gap-2")

                    def add_participant():
                        with participant_container:
                            participant_input = (
                                ui.input(f"Friend {len(self.participant_inputs) + 1} user ID")
                                .props("outlined dense")
                                .classes("tb-input w-full")
                            )
                            self.participant_inputs.append(participant_input)

                    add_participant()
                    ui.button("Add another friend", icon="add", on_click=add_participant).props("flat dense").classes(
                        "tb-btn-quiet"
                    )

                    ui.label("Playlist").classes("tb-section-label mt-2")
                    self.playlist_name_input = (
                        ui.input("Name", placeholder="[BLEND] you + friend <date>")
                        .props("outlined dense")
                        .classes("tb-input w-full")
                    )
                    with ui.column().classes("w-full gap-0"):
                        self.target_size_slider = ui.slider(min=20, max=100, step=5, value=50).classes("w-full")
                        ui.label().bind_text_from(
                            self.target_size_slider, "value", lambda value: f"{int(value)} tracks"
                        ).classes("tb-hint")

                    with ui.row().classes("w-full items-center gap-2 no-wrap"):
                        (
                            ui.button("Make blend", on_click=self._run_blend)
                            .classes("tb-btn w-full")
                            .bind_enabled_from(self, "blending", backward=lambda blending: not blending)
                        )
                        ui.spinner("audio", size="sm").bind_visibility_from(self, "blending")

                self.result_card = ui.column().classes("tb-card p-5 gap-3").style("flex: 1 1 22rem; min-width: 0;")
                self.result_card.set_visibility(False)
