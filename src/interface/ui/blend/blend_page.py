from datetime import datetime

from nicegui import run, ui
from spotipy import SpotifyException

from application.blend.adapter_factory import make_adapter
from application.blend.blend_engine import BlendAdapter, BlendEngine, build_blend_description
from domain.blend.models import BlendConfig, BlendResult, Platform, ScoredTrack
from domain.exceptions import AccountNotConnectedError
from domain.playlists.models import Playlist
from interface.ui.layout import NiceGUIPage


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
    ui.label(text).style(
        "background: var(--accent-hover); color: var(--accent); border: 1px solid var(--border);"
        "border-radius: 999px; padding: 2px 10px; font-size: 0.8rem;"
    )


def _track_row(position: int, track: ScoredTrack, is_shared: bool) -> None:
    with ui.row().classes("w-full items-center gap-3 no-wrap"):
        ui.label(str(position)).style("color: var(--muted); width: 1.5rem; text-align: right; font-size: 0.8rem;")
        with ui.column().classes("gap-0").style("min-width: 0; flex: 1;"):
            ui.label(track.name or track.uri).classes("ellipsis").style("color: var(--text);")
            ui.label(", ".join(track.artist_names)).classes("ellipsis").style("color: var(--muted); font-size: 0.8rem;")
        if is_shared:
            ui.label("shared").style(
                "color: var(--accent); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.05em;"
            )


def _default_playlist_name(user_ids: list[str]) -> str:
    date = datetime.today().strftime("%Y-%m-%d")
    return f"[BLEND] {' + '.join(user_ids)} {date}"


class BlendPage(NiceGUIPage):
    def __init__(self):
        self.initiator_user_id: str = ""
        self.participant_inputs: list[ui.input] = []
        self.playlist_name_input: ui.input | None = None
        self.target_size_slider: ui.slider | None = None
        self.result_card: ui.card | None = None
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
            ui.label(playlist.name).style("color: var(--text); font-size: 1.1rem; font-weight: 600;")
            ui.link("Open on Spotify", playlist.external_url).style("color: var(--accent); text-decoration: underline;")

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
        with ui.column().classes("items-center w-full mt-10 gap-6"):
            with ui.card().classes("tb-card w-full max-w-lg p-6 gap-4"):
                ui.label("Blend").style("color: var(--accent); font-size: 1.5rem; font-weight: 700;")

                ui.label("Users").style("color: var(--muted); font-size: 0.85rem; text-transform: uppercase;")

                initiator_input = ui.input("Your Spotify user ID").props("outlined").classes("tb-input w-full")
                initiator_input.on("change", lambda e: setattr(self, "initiator_user_id", e.sender.value))

                participant_container = ui.column().classes("w-full gap-2")

                def add_participant():
                    with participant_container:
                        inp = (
                            ui.input(f"Participant {len(self.participant_inputs) + 1} user ID")
                            .props("outlined")
                            .classes("tb-input w-full")
                        )
                        self.participant_inputs.append(inp)

                ui.button("+ Add participant", on_click=add_participant).props("flat").style("color: var(--accent);")

                ui.separator().style("border-color: var(--border);")

                ui.label("Playlist settings").style(
                    "color: var(--muted); font-size: 0.85rem; text-transform: uppercase;"
                )

                self.playlist_name_input = ui.input("Playlist name").props("outlined").classes("tb-input w-full")

                with ui.column().classes("w-full gap-1"):
                    ui.label("Target size").style("color: var(--muted); font-size: 0.85rem;")
                    self.target_size_slider = (
                        ui.slider(min=20, max=100, value=50).classes("w-full").style("accent-color: var(--accent);")
                    )
                    ui.label().bind_text_from(self.target_size_slider, "value", lambda v: f"{int(v)} tracks").style(
                        "color: var(--muted); font-size: 0.8rem;"
                    )

                with ui.row().classes("w-full items-center gap-2 no-wrap mt-2"):
                    (
                        ui.button("Generate Blend", on_click=self._run_blend)
                        .classes("tb-btn w-full")
                        .bind_enabled_from(self, "blending", backward=lambda blending: not blending)
                    )
                    ui.spinner("audio", size="sm").bind_visibility_from(self, "blending")

            self.result_card = ui.card().classes("tb-card w-full max-w-lg p-6 gap-2")
            self.result_card.set_visibility(False)
