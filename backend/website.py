"""Send the finished website to the browser, so that the whole app has one address."""

import mimetypes
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import HTMLResponse, Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

NOT_BUILT = (
    "<!doctype html><title>Real or AI</title><h1>The website is not built yet</h1>"
    "<p>Run this in the project folder, then reload the page:</p>"
    "<pre>npm --prefix frontend ci\nnpm --prefix frontend run build</pre>"
)
NO_FUNCTION = "The server does not have this function."

# What the pages may load and do. Everything comes from our own server, so a script that somebody
# else smuggles into a page does not run, and no other website can show our pages inside its own
PAGE_RULES = "; ".join(
    [
        "default-src 'self'",
        "img-src 'self' blob: data:",  # blob: is the preview of a photo before the upload
        "media-src 'self' blob:",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
)
ONE_YEAR = 365 * 24 * 60 * 60

# Windows sometimes knows other types for these files, and then browsers refuse them
for ending, kind in {
    ".js": "text/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".woff2": "font/woff2",
}.items():
    mimetypes.add_type(kind, ending)


class Website(StaticFiles):
    """The files of the website. All its screens are in one page, so each address gets that page."""

    def __init__(self, folder: Path) -> None:
        super().__init__(directory=folder, check_dir=False)
        self.folder = folder

    async def check_config(self) -> None:
        """Do not stop if the folder is missing. Then the page says how to build the website."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        """Return a file, or the page of the website for the address of a screen."""
        path = path.replace("\\", "/")
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, NO_FUNCTION)
        if not (self.folder / "index.html").is_file():
            return HTMLResponse(NOT_BUILT, 503)
        if path in (".", "index.html"):
            return await self.get_page(scope)
        try:
            reply = await super().get_response(path, scope)
        except HTTPException as error:
            is_screen = error.status_code == 404 and "." not in path.split("/")[-1]
            if not is_screen:
                raise
            return await self.get_page(scope)
        # The names of these files change with their content, so browsers can keep them
        is_kept = path.startswith("assets/")
        reply.headers["Cache-Control"] = (
            f"public, max-age={ONE_YEAR}, immutable" if is_kept else "no-cache"
        )
        return reply

    async def get_page(self, scope: Scope) -> Response:
        """Return the page. "no-cache" lets the browser ask each time if there is a newer one."""
        reply = await super().get_response("index.html", scope)
        reply.headers["Cache-Control"] = "no-cache"
        reply.headers["Content-Security-Policy"] = PAGE_RULES
        return reply
