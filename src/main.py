import uvicorn
from fastapi import FastAPI

from interface.api.blend.app import app as blend_app
from interface.api.event_scanner.app import app as event_scanner_app
from interface.api.playlist_editor.app import app as playlist_editor_app
from interface.api.playlist_manager.app import app as playlist_manager_app
from interface.api.smart_playlists.app import app as smart_playlists_app
from interface.api.spotify_auth.app import (
    app as spotify_auth_app,
    callback_router,
)
from interface.api.tracklist_import.app import app as tracklist_import_app
from interface.background_jobs import run_background_jobs
from interface.frontend import create_frontend_router

app = FastAPI(title="TasteBud", lifespan=run_background_jobs)
app.mount("/event-scanner-api", event_scanner_app)
app.mount("/playlist-manager-api", playlist_manager_app)
app.mount("/blend-api", blend_app)
app.mount("/smart-playlists-api", smart_playlists_app)
app.mount("/playlist-editor-api", playlist_editor_app)
app.mount("/tracklist-import-api", tracklist_import_app)
app.mount("/spotify-auth-api", spotify_auth_app)
app.include_router(callback_router)
# Last, because it answers every other path with the React app
app.include_router(create_frontend_router())

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
