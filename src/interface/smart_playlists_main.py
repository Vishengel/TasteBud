from nicegui import ui

from interface.ui.layout import common_layout
from interface.ui.smart_playlists.smart_playlists_page import SmartPlaylistsPage


@ui.page("/smart-playlists")
async def page():
    await common_layout(SmartPlaylistsPage(), active_route="/smart-playlists")
