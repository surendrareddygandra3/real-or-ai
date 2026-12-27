"""Protection against guessing passwords, and against requests from other websites."""

import math
import time
from collections.abc import Awaitable, Callable
from threading import Lock

from fastapi import HTTPException, Request, Response
from fastapi.responses import JSONResponse

WAIT_MINUTES = 15
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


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
