"""Protection against guessed passwords, other websites, huge uploads and unexpected errors."""

import math
import time
from collections.abc import Awaitable, Callable
from threading import Lock

from fastapi import HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

WAIT_MINUTES = 15
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
MOST_FORM_BYTES = 64 * 1024  # much more than any name, email or password needs

UPLOAD_TOO_BIG = "This is too much data. Choose a smaller file."
WRONG_REQUEST = "Something is missing or wrong in this request."
DELETED = "This was deleted in the meantime."
UNEXPECTED = "Something went wrong on our side. Try again in a moment."


class TryLimit:
    """Counts tries, and refuses more of them for a while if there were too many.

    The tries are kept in memory, so they are forgotten when the server starts again.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self.tries: dict[str, list[float]] = {}
        self.lock = Lock()

    def start(self, key: str, most: int) -> None:
        """Count one try. Raises HTTPException if there were too many already.

        A try counts before its answer is known. So many tries at the same moment do not help.
        """
        oldest = self.clock() - WAIT_MINUTES * 60
        with self.lock:
            recent = {k: [at for at in times if at > oldest] for k, times in self.tries.items()}
            self.tries = {k: times for k, times in recent.items() if times}
            times = self.tries.setdefault(key, [])
            if len(times) >= most:
                seconds = math.ceil(times[-most] - oldest)
                minutes = math.ceil(seconds / 60)
                wait = f"{minutes} minutes" if minutes > 1 else "1 minute"
                message = f"Too many tries. Wait {wait}, then try again."
                raise HTTPException(429, message, headers={"Retry-After": str(seconds)})
            times.append(self.clock())

    def forget(self, key: str) -> None:
        """Forget all tries of a key, after a correct one."""
        with self.lock:
            self.tries.pop(key, None)

    def forget_one(self, key: str) -> None:
        """Forget the newest try of a key."""
        with self.lock:
            if self.tries.get(key):
                self.tries[key].pop()


async def refuse_other_websites(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Refuse changes that another website asks for in the name of a user.

    Browsers say in "Sec-Fetch-Site" where a request comes from, and a website cannot change it.
    """
    source = request.headers.get("sec-fetch-site", "none")
    if request.method not in SAFE_METHODS and source not in ("same-origin", "none"):
        return JSONResponse({"detail": "This request came from another website."}, 403)
    return await call_next(request)


async def add_safety_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Tell the browser to be strict with everything that we send."""
    reply = await call_next(request)
    reply.headers["X-Content-Type-Options"] = "nosniff"  # do not guess the type of a file
    reply.headers["X-Frame-Options"] = "DENY"  # do not show us inside another website
    reply.headers["Referrer-Policy"] = "same-origin"  # do not tell others which page was open
    reply.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
    return reply


class UploadLimit:
    """Stops uploads that are too big, also from visitors who are not logged in."""

    def __init__(self, app: ASGIApp, photo_path: str, most_photo_bytes: int) -> None:
        self.app = app
        self.photo_path = photo_path
        self.most_photo_bytes = most_photo_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Pass a request on, and count its bytes while they arrive."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        is_photo = scope["path"] == self.photo_path
        most = self.most_photo_bytes if is_photo else MOST_FORM_BYTES
        size = dict(scope["headers"]).get(b"content-length", b"0")
        if not size.isdigit() or int(size) > most:
            await JSONResponse({"detail": UPLOAD_TOO_BIG}, 413)(scope, receive, send)
            return
        total = 0

        async def count_and_receive() -> Message:
            nonlocal total
            message = await receive()
            total += len(message.get("body", b""))
            if total > most:  # the browser did not say the size, or it was not true
                raise HTTPException(413, UPLOAD_TOO_BIG)
            return message

        await self.app(scope, count_and_receive, send)


async def explain_wrong_request(_: Request, error: RequestValidationError) -> JSONResponse:
    """Send a short text for a wrong request. Never repeat what the user typed."""
    fields = sorted({str(problem["loc"][-1]) for problem in error.errors()})
    return JSONResponse({"detail": WRONG_REQUEST, "fields": fields}, 422)


async def explain_deleted(_: Request, __: Exception) -> JSONResponse:
    """Say that something is gone, if it was deleted while a request was still using it."""
    return JSONResponse({"detail": DELETED}, 404)


async def explain_unexpected_error(_: Request, __: Exception) -> JSONResponse:
    """Send a clear text instead of a technical error. The details are only in our log."""
    return JSONResponse({"detail": UNEXPECTED}, 500)
