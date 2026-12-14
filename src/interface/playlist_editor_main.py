from nicegui import ui

from interface.ui.layout import common_layout
from interface.ui.playlist_editor.playlist_editor_page import PlaylistEditorPage


@ui.page("/playlist-editor")
async def page():
    await common_layout(PlaylistEditorPage(), active_route="/playlist-editor")
