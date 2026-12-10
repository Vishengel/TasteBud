import asyncio
import datetime
import logging

from nicegui import ui

from application.event_scanner.event_sources.event_source_base import EventSourceType
from application.event_scanner.event_sources.event_source_factory import event_source_factory
from application.event_scanner.relevancy.relevancy_score_registry import RelevancyScoreRegistry
from domain.events.models import Event
from infrastructure.lastfm.relevancy_score import LastFMPeriodOption
from interface.ui.layout import NiceGUIPage

logger = logging.getLogger(__name__)


class EventScannerPage(NiceGUIPage):
    def __init__(self):
        self.start_date = datetime.date.today().isoformat()  # ISO string, as the date input reads and writes it
        self.loading_events: bool = False
        self.events_loaded: bool = False
        self.relevancy_score_registry = RelevancyScoreRegistry()
        self._event_source_map = event_source_factory(set(EventSourceType))
        self._source_enabled: dict[EventSourceType, bool] = dict.fromkeys(self._event_source_map, True)
        self._source_genre: dict[EventSourceType, str | None] = dict.fromkeys(self._event_source_map)

    async def create_page(self):
        with ui.row().classes("justify-center items-start w-full mt-10"):
            with ui.column().classes("w-2/3 gap-4 tb-card p-6"):
                ui.label("Event Scanner").style("color: var(--accent); font-size: 1.5rem; font-weight: 700;")

                with ui.row().classes("gap-4 items-center flex-wrap"):
                    ui.date_input("Start date", value=self.start_date).props("outlined").bind_value(
                        self, "start_date"
                    ).classes("tb-input")

                    for source_type, source in self._event_source_map.items():
                        label = source_type.value.capitalize()
                        ui.checkbox(label).bind_value(self._source_enabled, source_type)
                        genres = source.get_genres()
                        if genres:
                            ui.select(
                                label=f"{label} genre",
                                options=genres,
                            ).props("outlined").bind_value(self._source_genre, source_type).bind_visibility_from(
                                self._source_enabled, source_type
                            ).classes("tb-input tb-select")

                    ui.checkbox("LastFM scoring").bind_value(self.relevancy_score_registry.lastfm_score, "active")

                    (
                        ui.input("LastFM username")
                        .props("outlined")
                        .on("blur", self.relevancy_score_registry.lastfm_score.prepare_top_artists)
                        .on("keydown.enter", self.relevancy_score_registry.lastfm_score.prepare_top_artists)
                        .bind_value(self.relevancy_score_registry.lastfm_score, "username")
                        .bind_visibility_from(self.relevancy_score_registry.lastfm_score, "active")
                        .classes("tb-input")
                    )

                    ui.select(
                        label="Period",
                        options=[p.value for p in LastFMPeriodOption],
                        value=self.relevancy_score_registry.lastfm_score.period.value,
                        on_change=lambda e: self.relevancy_score_registry.lastfm_score.set_period(
                            LastFMPeriodOption(e.value)
                        ),
                    ).props("outlined").bind_visibility_from(
                        self.relevancy_score_registry.lastfm_score, "active"
                    ).classes("tb-input tb-select")

                    self.lastfm_spinner = ui.spinner(size="sm").bind_visibility_from(
                        self.relevancy_score_registry.lastfm_score, "loading_top_artists"
                    )

                with ui.row().classes("items-center gap-2"):
                    self.scan_button = ui.button("Scan for events", on_click=self._scan_events).classes("tb-btn")
                    self.scan_button.bind_enabled_from(self, "block_scan_button", backward=lambda x: not x)
                    self.scan_spinner = ui.spinner("audio", size="sm").bind_visibility_from(self, "loading_events")

                columns = [
                    {"name": "hype", "label": "HYPE", "field": "hype", "sortable": True, "align": "left"},
                    {
                        "name": "distance",
                        "label": "Distance (km)",
                        "field": "distance",
                        "sortable": True,
                        "align": "left",
                    },
                    {
                        "name": "artist",
                        "label": "Artist",
                        "field": "artist",
                        "sortable": True,
                        "align": "left",
                        "style": "text-wrap: wrap",
                    },
                    {"name": "city", "label": "City", "field": "city", "sortable": True, "align": "left"},
                    {"name": "venue", "label": "Venue", "field": "venue", "sortable": True, "align": "left"},
                    {"name": "date", "label": "Date", "field": "date", "sortable": True, "align": "left"},
                    {"name": "url", "label": "URL", "field": "url", "sortable": True, "align": "left"},
                ]
                self.table = (
                    ui.table(columns=columns, rows=[], row_key="id")
                    .bind_visibility_from(self, "events_loaded")
                    .props("sort-by='hype' sort-descending")
                    .classes("tb-table w-full")
                )
                self.table.add_slot(
                    "body-cell-url",
                    """
                    <q-td :props="props">
                        <a :href="props.value" style="color: var(--accent);">{{ props.value }}</a>
                    </q-td>
                """,
                )

    @property
    def block_scan_button(self):
        return self.loading_events or self.relevancy_score_registry.lastfm_score.loading_top_artists

    async def _scan_events(self):
        self.loading_events = True
        try:
            events = await self._find_events()
        finally:
            self.loading_events = False

        self.table.rows = [self._event_to_row(idx, event) for idx, event in enumerate(events)]
        self.table.update()
        self.events_loaded = True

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
            "distance": self._get_distance_or_none(event),
            "artist": ", ".join(artist.name for artist in event.artists),
            "city": event.venue.location.city if event.venue.location else None,
            "venue": event.venue.name,
            "date": event.date,
            "url": event.url,
        }

    def _get_distance_or_none(self, event: Event) -> int | None:
        try:
            return round(self.relevancy_score_registry.distance_score.get_score(event))
        except ValueError:
            logger.warning("Could not determine the distance to %s at %s", event.url, event.venue.name)
            return None
