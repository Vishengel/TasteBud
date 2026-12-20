import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

logger = logging.getLogger(__name__)

FRONTEND_DIST_DIR: Path = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_frontend_router(dist_dir: Path = FRONTEND_DIST_DIR) -> APIRouter:
    """Serve the React build. Include it last: it answers every path the APIs don't, so React's router can."""
    router = APIRouter()
    root = dist_dir.resolve()
    index_file = root / "index.html"
    if not index_file.is_file():
        logger.warning("No frontend build in %s; run `npm run build` in frontend/", root)

    @router.get("/{path:path}", include_in_schema=False)
    def serve_frontend(path: str) -> FileResponse:
        candidate = (root / path).resolve()
        # resolve() undoes "..", so a path that ends up outside the build is never served
        if path and candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(candidate)
        # A missing script or image is an error; any other path is a page React draws itself
        if path.startswith("assets/") or not index_file.is_file():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        return FileResponse(index_file)

    return router
