from pathlib import Path
from typing import Protocol

from nicegui import app, ui

STATIC_PATH = Path(__file__).parent / "static"
STATIC_URL = "/tastebud-static"

NAV_LINKS = [
    ("/event-scanner", "Events"),
    ("/playlist-manager", "Playlists"),
    ("/smart-playlists", "Smart playlists"),
    ("/playlist-editor", "Editor"),
    ("/tracklist", "Tracklist"),
    ("/blend", "Blend"),
    ("/login", "Connect"),
]

app.add_static_files(STATIC_URL, STATIC_PATH)


class NiceGUIPage(Protocol):
    async def create_page(self) -> None: ...


def page_header(title: str, description: str) -> None:
    ui.html(f'<h1 class="tb-title">{title}</h1>', sanitize=False)
    ui.label(description).classes("tb-lede")


async def common_layout(nicegui_page: NiceGUIPage, active_route: str = ""):
    ui.dark_mode(True)
    ui.add_head_html(f'<link rel="stylesheet" href="{STATIC_URL}/tastebud.css">')
    ui.colors(primary="#f5b642")

    with ui.header().classes("tb-header items-center justify-between gap-4"):
        ui.link("TasteBud", "/").classes("tb-wordmark")

        # Nav links rendered as raw HTML so the active state can be styled without Quasar overrides
        nav_links_html = "".join(
            f'<a href="{route}" class="{"active" if route == active_route else ""}">{label}</a>'
            for route, label in NAV_LINKS
        )
        ui.html(f'<nav class="tb-nav">{nav_links_html}</nav>', sanitize=False)

    await nicegui_page.create_page()
