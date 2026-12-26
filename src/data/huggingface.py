"""Get single images from a Hugging Face collection, without downloading all of it."""

import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from src.common.logger import get_logger

logger = get_logger(__name__)

ROWS_URL = "https://datasets-server.huggingface.co/rows"
MAX_ROWS = 100  # the most rows that the website gives in one answer
TRIES = 4
TIMEOUT = 30  # seconds


def _get(url: str) -> bytes:
    """Open a web address, and try again when the internet or the website is slow."""
    for attempt in range(1, TRIES + 1):
        try:
            with urlopen(url, timeout=TIMEOUT) as answer:
                return answer.read()
        except (URLError, TimeoutError, ConnectionError) as error:
            # 4xx means our request is wrong, except 429, which means "slow down"
            wrong_request = isinstance(error, HTTPError) and error.code < 500 and error.code != 429
            if wrong_request or attempt == TRIES:
                raise
            # The address is not logged, because it holds a temporary access key
            logger.warning("Download problem (%s). Try %d of %d", error, attempt + 1, TRIES)
            time.sleep(2**attempt)
    raise AssertionError("unreachable")


def get_rows(dataset: str, start: int, count: int, split: str = "train") -> list[dict]:
    """Return rows of a collection. Each image in a row is a temporary web address."""
    rows: list[dict] = []
    for offset in range(start, start + count, MAX_ROWS):
        length = min(MAX_ROWS, start + count - offset)
        query = {"dataset": dataset, "config": "default", "split": split}
        answer = _get(f"{ROWS_URL}?{urlencode({**query, 'offset': offset, 'length': length})}")
        rows += [{"row_number": r["row_idx"], **r["row"]} for r in json.loads(answer)["rows"]]
    return rows


def row_link(dataset: str, row_number: int, split: str = "train") -> str:
    """Return the public page that shows one row."""
    return f"https://huggingface.co/datasets/{dataset}/viewer/default/{split}?row={row_number}"


def save_image(url: str, path: Path) -> int:
    """Download one image and return its size in bytes. A finished file is not downloaded again."""
    if path.exists():
        return path.stat().st_size
    path.parent.mkdir(parents=True, exist_ok=True)
    # Save under another name first, so a stopped download never looks finished
    unfinished = path.with_suffix(".part")
    unfinished.write_bytes(_get(url))
    unfinished.replace(path)
    return path.stat().st_size
