import asyncio
import datetime
import logging
from functools import partial

from nicegui import run, ui
from spotipy import SpotifyException

from application.event_scanner.event_sources.event_source_base import EventSourceType
from application.event_scanner.event_sources.event_source_factory import event_source_factory
from application.event_scanner.gig_preview import MAX_PREVIEW_ARTISTS, GigPreview, create_gig_preview
from application.event_scanner.preview_source_factory import make_preview_track_source
from application.event_scanner.relevancy.relevancy_score_registry import RelevancyScoreRegistry
from domain.events.calendar import build_ics_calendar
from domain.events.models import Event
from domain.exceptions import AccountNotConnectedError
from infrastructure.lastfm.relevancy_score import LastFMPeriodOption
from interface.ui.layout import NiceGUIPage, page_header

logger = logging.getLogger(__name__)

EVENT_COLUMNS: list[dict] = [
    {"name": "hype", "label": "Hype", "field": "hype", "sortable": True, "align": "left"},
    {"name": "artist", "label": "Artists", "field": "artist", "sortable": True, "align": "left"},
    {"name": "date", "label": "Date", "field": "date", "sortable": True, "align": "left"},
    {"name": "venue", "label": "Venue", "field": "venue", "sortable": True, "align": "left"},
    {"name": "city", "label": "City", "field": "city", "sortable": True, "align": "left"},
    {"name": "distance", "label": "Distance", "field": "distance", "sortable": True, "align": "right"},
    {"name": "url", "label": "", "field": "url", "align": "right"},
]

HYPE_CELL_SLOT = """
<q-td :props="props">
    <div class="tb-hype" :title="props.value + '% of your most played artist'">
        <div class="tb-hype-track">
            <div class="tb-hype-fill" :style="{width: Math.min(props.value, 100) + '%'}"></div>
        </div>
        <span class="tb-hype-value">{{ props.value }}</span>
    </div>
</q-td>
"""
ARTIST_CELL_SLOT = """
<q-td :props="props" style="white-space: normal; min-width: 14rem;">
    <span class="tb-artist">{{ props.value }}</span>
    <div v-if="props.row.similar_to" class="tb-hint">Similar to {{ props.row.similar_to }}</div>
</q-td>
"""
DATE_CELL_SLOT = """
<q-td :props="props">{{ props.row.date_label }}</q-td>
"""
DISTANCE_CELL_SLOT = """
<q-td :props="props">{{ props.value === null ? '' : props.value + ' km' }}</q-td>
"""
URL_CELL_SLOT = """
<q-td :props="props" style="white-space: nowrap;">
    <q-btn flat dense round size="sm" icon="event" class="tb-btn-quiet" aria-label="Add to calendar"
        @click="() => $parent.$emit('add_to_calendar', props.row.id)">
        <q-tooltip>Add to calendar</q-tooltip>
    </q-btn>
    <a v-if="props.value" :href="props.value" target="_blank" rel="noopener" class="tb-link q-ml-sm">Details</a>
</q-td>
"""
NO_DATA_SLOT = """
<div class="tb-hint q-pa-md">No shows match. Try an earlier date, another genre or a shorter filter.</div>
"""


def _build_summary(n_events: int, start_date: datetime.date) -> str:
    return f"{n_events} shows from {start_date.strftime('%A %d %B')}"


class EventScannerPage(NiceGUIPage):
    def __init__(self):
        self.start_date = datetime.date.today().isoformat()  # ISO string, as the date input reads and writes it
        self.loading_events: bool = False
        self._events: list[Event] = []
        self._all_rows: list[dict] = []
        self.only_shows_for_me: bool = False
        self.preview_user_id: str = ""
        self.preview_n_tracks_per_artist: int = 2
        self.creating_preview: bool = False
        self.events_loaded: bool = False
        self.relevancy_score_registry = RelevancyScoreRegistry()
        self._event_source_map = event_source_factory(set(EventSourceType))
        self._source_enabled: dict[EventSourceType, bool] = dict.fromkeys(self._event_source_map, True)
        self._source_genre: dict[EventSourceType, str | None] = dict.fromkeys(self._event_source_map)

    async def create_page(self):
        lastfm_score = self.relevancy_score_registry.lastfm_score

        with ui.column().classes("tb-page gap-6"):
            with ui.column().classes("gap-0"):
                page_header(
                    "Upcoming shows",
                    "Find concerts in the Netherlands and rank them by how much you play the artists on LastFM.",
                )

            with ui.column().classes("tb-card w-full p-5 gap-4"):
                with ui.row().classes("gap-4 items-center flex-wrap"):
                    ui.date_input("From", value=self.start_date).props("outlined dense").bind_value(
                        self, "start_date"
                    ).classes("tb-input")

                    for source_type, source in self._event_source_map.items():
                        label = source_type.value.capitalize()
                        ui.checkbox(label).bind_value(self._source_enabled, source_type)
                        genres = source.get_genres()
                        if genres:
                            ui.select(label="Genre", options=genres, clearable=True).props("outlined dense").bind_value(
                                self._source_genre, source_type
                            ).bind_visibility_from(self._source_enabled, source_type).classes("tb-input").style(
                                "min-width: 12rem;"
                            )

                with ui.row().classes("gap-4 items-center flex-wrap"):
                    ui.switch("Rank by my LastFM plays").bind_value(lastfm_score, "active")
                    (
                        ui.input("LastFM username")
                        .props("outlined dense")
                        .on("blur", lastfm_score.prepare_top_artists)
                        .on("keydown.enter", lastfm_score.prepare_top_artists)
                        .bind_value(lastfm_score, "username")
                        .bind_visibility_from(lastfm_score, "active")
                        .classes("tb-input")
                    )
                    ui.select(
                        label="Listening period",
                        options=[period.value for period in LastFMPeriodOption],
                        value=lastfm_score.period.value,
                        on_change=lambda e: lastfm_score.set_period(LastFMPeriodOption(e.value)),
                    ).props("outlined dense").bind_visibility_from(lastfm_score, "active").classes("tb-input").style(
                        "min-width: 10rem;"
                    )
                    with (
                        ui.row().classes("items-center gap-2").bind_visibility_from(lastfm_score, "loading_top_artists")
                    ):
                        ui.spinner(size="sm")
                        ui.label("Loading your top artists").classes("tb-hint")

                with ui.row().classes("items-center gap-3"):
                    self.scan_button = ui.button("Find shows", on_click=self._scan_events).classes("tb-btn")
                    self.scan_button.bind_enabled_from(self, "block_scan_button", backward=lambda blocked: not blocked)
                    with ui.row().classes("items-center gap-2").bind_visibility_from(self, "loading_events"):
                        ui.spinner("audio", size="sm")
                        ui.label("Scanning the agenda, this takes a minute").classes("tb-hint")

            with ui.column().classes("w-full gap-3").bind_visibility_from(self, "events_loaded"):
                with ui.row().classes("w-full items-center justify-between gap-4 flex-wrap"):
                    self.summary_label = ui.label().classes("tb-section-label")
                    ui.space()
                    ui.switch("Only shows for me", on_change=self._apply_for_me_filter).bind_value(
                        self, "only_shows_for_me"
                    ).bind_visibility_from(self.relevancy_score_registry.lastfm_score, "active")
                    self.filter_input = (
                        ui.input(placeholder="Filter by artist, city or venue")
                        .props("outlined dense clearable")
                        .classes("tb-input")
                        .style("min-width: 18rem;")
                    )
                self.table = ui.table(columns=EVENT_COLUMNS, rows=[], row_key="id", pagination=25).classes("tb-table")
                self.table.bind_filter_from(self.filter_input, "value")
                self._install_table_slots()
                self.table.on("add_to_calendar", lambda e: self._download_calendar([self._events[e.args]]))
                ui.button(
                    "Download these shows as a calendar",
                    icon="event",
                    on_click=lambda: self._download_calendar(self._get_events_in_display_order()),
                ).props("flat dense").classes("tb-btn-quiet self-end")
                self._create_preview_panel()

    def _create_preview_panel(self) -> None:
        with ui.column().classes("tb-card w-full p-5 gap-3"):
            ui.label("Preview these shows").style("font-size: 1.1rem; font-weight: 600;")
            ui.label(
                f"Make a Spotify playlist with the top tracks of up to {MAX_PREVIEW_ARTISTS} artists from this list, "
                "highest hype first, or soonest first without LastFM ranking."
            ).classes("tb-hint")
            with ui.row().classes("items-center gap-4 flex-wrap"):
                ui.input("Your Spotify user ID").props("outlined dense").bind_value(self, "preview_user_id").classes(
                    "tb-input"
                )
                ui.select({1: "1 track per artist", 2: "2 tracks per artist", 3: "3 tracks per artist"}).props(
                    "outlined dense"
                ).bind_value(self, "preview_n_tracks_per_artist").classes("tb-input")
                (
                    ui.button("Make preview playlist", on_click=self._create_gig_preview)
                    .classes("tb-btn")
                    .bind_enabled_from(self, "creating_preview", backward=lambda creating: not creating)
                )
                ui.spinner("audio", size="sm").bind_visibility_from(self, "creating_preview")
            self.preview_result = ui.column().classes("gap-1")

    async def _create_gig_preview(self) -> None:
        user_id = (self.preview_user_id or "").strip()
        if not user_id:
            ui.notify("Enter your Spotify user ID to make the playlist in your account", type="warning")
            return
        try:
            source = make_preview_track_source(user_id)
        except AccountNotConnectedError:
            ui.notify(f'"{user_id}" has not connected Spotify yet. Connect via the Connect tab first.', type="warning")
            return

        playlist_name = f"[GIGS] Shows from {datetime.date.fromisoformat(self.start_date).strftime('%d %b %Y')}"
        create_preview = partial(
            create_gig_preview,
            source=source,
            events=self._get_events_in_display_order(),
            playlist_name=playlist_name,
            n_tracks_per_artist=self.preview_n_tracks_per_artist,
        )
        self.creating_preview = True
        try:
            # Spotify calls block, so they run in a thread to keep the page responsive
            preview = await run.io_bound(create_preview)
        except ValueError as exc:
            ui.notify(str(exc), type="warning")
            return
        except SpotifyException as exc:
            ui.notify(f"Spotify refused: {exc.msg}", type="negative")
            return
        finally:
            self.creating_preview = False

        self._show_gig_preview(preview)

    def _show_gig_preview(self, preview: GigPreview) -> None:
        self.preview_result.clear()
        with self.preview_result:
            ui.link(
                f"Open {preview.playlist.name} on Spotify ({preview.playlist.n_tracks} tracks)",
                preview.playlist.external_url,
                new_tab=True,
            ).classes("tb-link")
            if preview.missing_artist_names:
                ui.label(f"Not found on Spotify: {', '.join(preview.missing_artist_names)}").classes("tb-hint")

    def _download_calendar(self, events: list[Event]) -> None:
        file_name = "tastebud-show.ics" if len(events) == 1 else "tastebud-shows.ics"
        ui.download(build_ics_calendar(events).encode(), filename=file_name, media_type="text/calendar")

    def _get_events_in_display_order(self) -> list[Event]:
        if self.relevancy_score_registry.lastfm_score.active:
            ordered_rows = sorted(self.table.rows, key=lambda row: row["hype"] or 0, reverse=True)
        else:
            ordered_rows = sorted(self.table.rows, key=lambda row: row["date"])
        return [self._events[row["id"]] for row in ordered_rows]

    @property
    def block_scan_button(self):
        return self.loading_events or self.relevancy_score_registry.lastfm_score.loading_top_artists

    async def _scan_events(self):
        self.loading_events = True
        try:
            events = await self._find_events()
            # Distances need a geocoding call per new city, which would freeze every open page if run here
            rows = await run.io_bound(self._build_rows, events)
        finally:
            self.loading_events = False

        self._show_events(events, rows)

    def _build_rows(self, events: list[Event]) -> list[dict]:
        return [self._event_to_row(idx, event) for idx, event in enumerate(events)]

    def _show_events(self, events: list[Event], rows: list[dict]) -> None:
        rank_by_hype = self.relevancy_score_registry.lastfm_score.active
        self._events = events
        self._all_rows = rows
        self._apply_for_me_filter()
        self.table.columns = [column for column in EVENT_COLUMNS if rank_by_hype or column["name"] != "hype"]
        self.table.pagination = {
            "rowsPerPage": 25,
            "sortBy": "hype" if rank_by_hype else "date",
            "descending": rank_by_hype,
        }
        self.table.update()
        self.summary_label.text = _build_summary(len(events), datetime.date.fromisoformat(self.start_date))
        self.events_loaded = True

    def _apply_for_me_filter(self) -> None:
        # Shows for me: an artist I play, or one LastFM calls similar to an artist I play
        if self.only_shows_for_me and self.relevancy_score_registry.lastfm_score.active:
            self.table.rows = [row for row in self._all_rows if row["hype"] or row["similar_to"]]
        else:
            self.table.rows = list(self._all_rows)
        self.table.update()

    def _install_table_slots(self) -> None:
        self.table.add_slot("body-cell-hype", HYPE_CELL_SLOT)
        self.table.add_slot("body-cell-artist", ARTIST_CELL_SLOT)
        self.table.add_slot("body-cell-date", DATE_CELL_SLOT)
        self.table.add_slot("body-cell-distance", DISTANCE_CELL_SLOT)
        self.table.add_slot("body-cell-url", URL_CELL_SLOT)
        self.table.add_slot("no-data", NO_DATA_SLOT)

    async def _find_events(self) -> list[Event]:
        start_date = datetime.date.fromisoformat(self.start_date)
        enabled_sources = [
            (source, self._source_genre.get(source_type))
            for source_type, source in self._event_source_map.items()
            if self._source_enabled.get(source_type)
        ]
        results = await asyncio.gather(
            *[source.find_events(start_date=start_date, genre=genre) for source, genre in enabled_sources]
        )
        return [event for result in results for event in result]

    def _event_to_row(self, idx: int, event: Event) -> dict:
        lastfm_score = self.relevancy_score_registry.lastfm_score
        return {
            "id": idx,
            "hype": round(lastfm_score.get_score(event)) if lastfm_score.active else None,
            "similar_to": ", ".join(lastfm_score.get_similar_top_artist_names(event)) if lastfm_score.active else "",
            "distance": self._get_distance_or_none(event),
            "artist": ", ".join(artist.name for artist in event.artists),
            "city": event.venue.location.city if event.venue.location else None,
            "venue": event.venue.name,
            "date": event.date.isoformat(),
            "date_label": event.date.strftime("%a %d %b"),
            "url": event.url,
        }

    def _get_distance_or_none(self, event: Event) -> int | None:
        try:
            return round(self.relevancy_score_registry.distance_score.get_score(event))
        except ValueError:
            logger.warning("Could not determine the distance to %s at %s", event.url, event.venue.name)
            return None
