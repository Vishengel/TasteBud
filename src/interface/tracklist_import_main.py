from nicegui import ui

from interface.ui.layout import common_layout
from interface.ui.tracklist_import.tracklist_import_page import TracklistImportPage


@ui.page("/tracklist")
async def page():
    await common_layout(TracklistImportPage(), active_route="/tracklist")
