"""Let many users work at the same time on a real server, and look for mix-ups and errors.

Run: python -m scripts.check_many_users
It starts its own server with an empty database, which is removed afterwards.
"""

import argparse
import secrets
import statistics
import sys
import tempfile
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

import httpx
import uvicorn

from backend.main import create_app
from scripts.check_light_models import SETS
from scripts.report_final_tests import read_rows
from src.common.config import RESULTS_DIR
from src.common.logger import get_logger, setup_logging

logger = get_logger("scripts.check_many_users")


@contextmanager
def run_server(folder: Path) -> Iterator[str]:
    """Run a real server on a free port. Gives its address."""
    app = create_app(database_file=folder / "check.db")
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_config=None, access_log=False))
    thread = Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            raise RuntimeError("The server did not start")
        time.sleep(0.1)
    yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    server.should_exit = True
    thread.join()


def answers_of(check: dict) -> list[tuple]:
    """Return only the answers of a check, to compare them."""
    return [(answer["answer"], answer["confidence"]) for answer in check["answers"]]


def work(address: str, number: int, photos: list[Path]) -> dict:
    """Do what one user does: sign up, check photos, open them, get a report, delete all."""
    times, answers = [], {}
    with httpx.Client(base_url=address, timeout=120) as user:
        person = {
            "name": f"User {number}",
            "email": f"user{number}@example.com",
            "password": secrets.token_hex(),
        }
        user.post("/api/accounts", json=person).raise_for_status()
        for photo in photos:
            name = f"user{number}-{photo.stem}.jpg"
            start = time.perf_counter()
            reply = user.post("/api/checks", files={"photo": (name, photo.read_bytes())})
            times.append(time.perf_counter() - start)
            check = reply.raise_for_status().json()
            answers[photo.name] = answers_of(check)
            opened = user.get(f"/api/checks/{check['id']}").raise_for_status().json()
            assert (opened["file_name"], answers_of(opened)) == (name, answers_of(check))
        history = user.get("/api/checks").raise_for_status().json()
        assert history["total"] == len(photos)
        assert all(row["file_name"].startswith(f"user{number}-") for row in history["checks"])
        report = user.get(f"/api/checks/{check['id']}/report").raise_for_status()
        assert report.content.startswith(b"%PDF")
        user.post("/api/account/delete", json={"password": person["password"]}).raise_for_status()
    return {"times": times, "answers": answers}


def main() -> int:
    """Return 1 if a user gets a wrong answer, or something of another user."""
    parser = argparse.ArgumentParser(description="Let many users work at the same time")
    parser.add_argument("--users", type=int, default=8)
    parser.add_argument("--photos", type=int, default=4, help="photos of each user")
    options = parser.parse_args()
    setup_logging("check_many_users")
    folder, file_name = next(iter(SETS.values()))
    names = [row["file_name"] for row in read_rows(RESULTS_DIR / file_name)]
    photos = [folder / name for name in names[:: len(names) // options.photos][: options.photos]]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
        with run_server(Path(empty)) as address, ThreadPoolExecutor(options.users) as pool:
            alone = work(address, 0, photos)
            jobs = [pool.submit(work, address, n, photos) for n in range(1, options.users + 1)]
            together = [job.result() for job in jobs]
        left = len(list((Path(empty) / "photos").iterdir()))
    same = sum(result["answers"] == alone["answers"] for result in together)
    times = [seconds for result in together for seconds in result["times"]]
    logger.info("[6.8] Users with the right answers: %d of %d", same, options.users)
    logger.info("[6.8] Photos left after all users deleted their accounts: %d", left)
    middle = statistics.median
    logger.info("[6.8] One photo, one user: %.2f s", middle(alone["times"]))
    logger.info(
        "[6.8] One photo, %d users: %.2f s in the middle, %.2f s at most",
        options.users,
        middle(times),
        max(times),
    )
    is_fine = same == options.users and left == 0
    logger.info("RESULT: %s", "no mix-ups and no errors" if is_fine else "SOMETHING IS WRONG")
    return 0 if is_fine else 1


if __name__ == "__main__":
    sys.exit(main())
