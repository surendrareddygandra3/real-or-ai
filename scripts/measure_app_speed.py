"""Measure how long a user waits for an answer, with real photos on a real server.

Run: python -m scripts.measure_app_speed
It starts its own server with an empty database, which is removed afterwards.
"""

import argparse
import csv
import os
import secrets
import sys
import tempfile
import time
from io import BytesIO
from pathlib import Path

import httpx
import numpy as np
from PIL import Image

from scripts.check_light_models import SETS
from scripts.check_many_users import run_server
from scripts.report_final_tests import read_rows
from src.common.config import RESULTS_DIR
from src.common.logger import get_logger, setup_logging

logger = get_logger("scripts.measure_app_speed")
RESULT_FILE = RESULTS_DIR / "app-speed.csv"
PHONE_SIZE = (4000, 3000)  # 12 megapixels, as most phones make them


def timed(user: httpx.Client, method: str, address: str, **options) -> tuple[float, httpx.Response]:
    """Ask the server for something. Returns the seconds and the answer."""
    start = time.perf_counter()
    reply = user.request(method, address, **options).raise_for_status()
    return time.perf_counter() - start, reply


def as_phone_photo(content: bytes) -> bytes:
    """Return the same photo with 12 megapixels, like the original of a phone."""
    with Image.open(BytesIO(content)) as photo:
        size = PHONE_SIZE if photo.width >= photo.height else PHONE_SIZE[::-1]
        file = BytesIO()
        photo.convert("RGB").resize(size, Image.Resampling.BICUBIC).save(file, "JPEG", quality=95)
    return file.getvalue()


def main() -> int:
    """Time the check, the important parts and the PDF, and save the numbers."""
    parser = argparse.ArgumentParser(description="Measure how long a user waits")
    parser.add_argument("--photos", type=int, default=50)
    options = parser.parse_args()
    setup_logging("measure_app_speed")
    folder, file_name = SETS["real-life"]
    names = [row["file_name"] for row in read_rows(RESULTS_DIR / file_name)]
    names = [names[i] for i in np.linspace(0, len(names) - 1, options.photos).astype(int)]
    photos = [(folder / name).read_bytes() for name in names]
    phone_photos = [as_phone_photo(content) for content in photos[:: max(1, options.photos // 10)]]
    tests = {"Shared photo": photos, "Phone photo with 12 megapixels": phone_photos}

    times: dict[str, list[float]] = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
        start = time.perf_counter()
        with (
            run_server(Path(empty)) as address,
            httpx.Client(base_url=address, timeout=120) as user,
        ):
            times["Start of the server"] = [time.perf_counter() - start]
            form = {"name": "Test", "email": "speed@example.com", "password": secrets.token_hex()}
            user.post("/api/accounts", json=form).raise_for_status()
            checks = []
            for name, contents in tests.items():
                times[name] = []
                for content in contents:
                    files = {"photo": ("photo.jpg", content)}
                    seconds, reply = timed(user, "POST", "/api/checks", files=files)
                    times[name].append(seconds)
                    checks.append(reply.json()["id"])
            for name, part in {
                "Important parts of Model 1": "areas/cnn",
                "Important parts of Model 2": "areas/hybrid",
                "PDF, after the important parts": "report",
                "Open a saved check": "",
                "Photo of a saved check": "photo",
            }.items():
                addresses = [f"/api/checks/{check}/{part}".rstrip("/") for check in checks[:6]]
                times[name] = [timed(user, "GET", address)[0] for address in addresses]
            times["History with 20 checks"] = [
                timed(user, "GET", "/api/checks")[0] for _ in range(6)
            ]

    with RESULT_FILE.open("w", newline="", encoding="utf-8") as file:
        table = csv.writer(file)
        table.writerow(["what", "tries", "average_seconds", "middle_seconds", "slowest_seconds"])
        for name, seconds in times.items():
            row = [np.mean(seconds), np.median(seconds), max(seconds)]
            table.writerow([name, len(seconds), *(f"{value:.2f}" for value in row)])
            logger.info(
                "[8.2] %s: average %.2f s, middle %.2f s, slowest %.2f s (%d tries)",
                name,
                *row,
                len(seconds),
            )
    logger.info("Laptop with %d processor threads. Saved in %s", os.cpu_count(), RESULT_FILE.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
