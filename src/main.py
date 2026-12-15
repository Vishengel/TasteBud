import uvicorn
from fastapi import FastAPI
from nicegui import ui
from starlette.responses import RedirectResponse

# isort: off
import interface.event_scanner_main
import interface.playlist_manager_main
import interface.blend_main
import interface.smart_playlists_main
import interface.playlist_editor_main
import interface.tracklist_import_main
import interface.background_jobs
import interface.login_main  # noqa: F401

# isort: on
from interface.api.blend.app import app as blend_app
from interface.api.event_scanner.app import app as event_scanner_app
from interface.api.playlist_editor.app import app as playlist_editor_app
from interface.api.playlist_manager.app import app as playlist_manager_app
from interface.api.smart_playlists.app import app as smart_playlists_app
from interface.api.spotify_auth.app import (
    app as spotify_auth_app,
    callback_router,
)

app = FastAPI(title="TasteBud")
app.mount("/event-scanner-api", event_scanner_app)
app.mount("/playlist-manager-api", playlist_manager_app)
app.mount("/blend-api", blend_app)
app.mount("/smart-playlists-api", smart_playlists_app)
app.mount("/playlist-editor-api", playlist_editor_app)
app.mount("/spotify-auth-api", spotify_auth_app)
# Before NiceGUI's pages, so Spotify's redirect reaches the JSON route
app.include_router(callback_router)


@ui.page("/")
async def root():
    return RedirectResponse("/event-scanner")


# NiceGUI mounts itself at "/" after the APIs, so the API mounts above keep precedence
ui.run_with(app, title="TasteBud")

if __name__ == "__main__":
    # ui.run would start NiceGUI's own app and leave the mounted APIs unreachable, so serve the combined app
    uvicorn.run(app, host="0.0.0.0", port=8000)
