"""Start the server of the app.

Run from the project folder: python -m backend.main
Then open http://127.0.0.1:8000 for the test page, or /docs for all functions.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse

from backend import important_areas, photo_check
from src.common.config import LIGHT_MODELS_DIR
from src.common.logger import get_logger, setup_logging
from src.light.checker import LightModel, load_light_models

logger = get_logger("backend.main")

TEST_PAGE = Path(__file__).parent / "static" / "test-page.html"


def create_app(models: dict[str, LightModel] | None = None) -> FastAPI:
    """Return the server. Tests can give their own models."""

    @asynccontextmanager
    async def start_and_stop(app: FastAPI) -> AsyncIterator[None]:
        # Loaded once at the start, so that no user has to wait for it
        app.state.models = models or load_light_models(
            LIGHT_MODELS_DIR, list(photo_check.MODEL_NAMES)
        )
        logger.info("Ready with %d models", len(app.state.models))
        yield
        logger.info("Stopped")

    app = FastAPI(title="Real or AI", version="0.1.0", lifespan=start_and_stop)
    app.include_router(photo_check.router)
    app.include_router(important_areas.router)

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
