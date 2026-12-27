"""Start the server of the app.

Run from the project folder: python -m backend.main
Then open http://127.0.0.1:8000 for the test page, or /docs for all functions.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from sqlalchemy import select

from backend import accounts, history, important_areas, photo_check, report, scores
from backend.database import Check, open_database
from backend.photo_store import PhotoStore
from backend.safety import (
    TryLimit,
    UploadLimit,
    explain_unexpected_error,
    explain_wrong_request,
    refuse_other_websites,
)
from src.common.config import DATABASE_FILE, LIGHT_MODELS_DIR
from src.common.logger import get_logger, setup_logging
from src.light.checker import LightModel, load_light_models

logger = get_logger("backend.main")

TEST_PAGE = Path(__file__).parent / "static" / "test-page.html"


def create_app(
    models: dict[str, LightModel] | None = None, database_file: Path = DATABASE_FILE
) -> FastAPI:
    """Return the server. Tests can give their own models and their own database."""

    @asynccontextmanager
    async def start_and_stop(app: FastAPI) -> AsyncIterator[None]:
        # Loaded once at the start, so that no user has to wait for it
        app.state.models = models or load_light_models(
            LIGHT_MODELS_DIR, list(photo_check.MODEL_NAMES)
        )
        app.state.database = open_database(database_file)
        app.state.photos = PhotoStore(database_file.parent / "photos")
        with app.state.database() as database:
            count = app.state.photos.delete_leftovers(set(database.scalars(select(Check.id))))
        if count:
            logger.info("Deleted %d photos that had no check", count)
        logger.info("Ready with %d models", len(app.state.models))
        yield
        app.state.database.kw["bind"].dispose()
        logger.info("Stopped")

    app = FastAPI(title="Real or AI", version="0.1.0", lifespan=start_and_stop)
    app.state.tries = TryLimit()
    # A little more than a photo may have, for the rest of the request
    most = photo_check.MOST_BYTES + 1024 * 1024
    app.add_middleware(UploadLimit, photo_path="/api/checks", most_photo_bytes=most)
    app.middleware("http")(refuse_other_websites)
    app.exception_handler(RequestValidationError)(explain_wrong_request)
    app.exception_handler(Exception)(explain_unexpected_error)
    app.include_router(accounts.router)
    app.include_router(history.account_router)
    app.include_router(scores.router)
    # Only for users who are logged in
    for part in (photo_check, history, important_areas, report):
        app.include_router(part.router, dependencies=[Depends(accounts.get_login)])

    @app.get("/api/health", tags=["Server"], summary="Is the server ready?")
    def health() -> dict[str, str]:
        """Return "ok" when the server can check photos."""
        return {"status": "ok"}

    @app.get("/", include_in_schema=False)
    def test_page() -> FileResponse:
        """Show a plain page for trying the check. The real website comes in Phase 7."""
        return FileResponse(TEST_PAGE)

    return app


def main() -> None:
    """Run the server on this computer only."""
    setup_logging("backend")
    # log_config=None sends the messages of the server to our own log
    uvicorn.run(create_app(), host="127.0.0.1", port=8000, log_config=None)


if __name__ == "__main__":
    main()
