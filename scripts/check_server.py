"""Send photos to the running server, and compare its answers with the saved scores.

Start the server first:  python -m backend.main
Then, in a second window: python -m scripts.check_server
"""

import argparse
import statistics
import sys
import time

import httpx
import numpy as np

from scripts.check_light_models import KINDS, SETS
from scripts.report_final_tests import read_rows
from scripts.report_new_exam import read_temperatures
from src.common.config import RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.light.checker import to_answer

logger = get_logger("scripts.check_server")

LARGEST_GAP = 0.001  # the server rounds the confidence


def is_same(answer: dict, score: float) -> bool:
    """Return True if an answer of the server fits the corrected score that was saved."""
    expected = to_answer(score)
    gap = abs(answer["confidence"] - expected.confidence)
    return answer["answer"] == expected.label and gap <= LARGEST_GAP


def main() -> int:
    """Return 1 if the server gives another answer for any photo."""
    parser = argparse.ArgumentParser(description="Compare the server with the saved scores")
    parser.add_argument("--address", default="http://127.0.0.1:8000")
    parser.add_argument("--photos", type=int, default=100, help="photos of each set")
    options = parser.parse_args()
    setup_logging("check_server")
    temperatures = read_temperatures()
    same, total, times = 0, 0, []
    with httpx.Client(base_url=options.address, timeout=30) as client:
        for folder, file_name in SETS.values():
            rows = read_rows(RESULTS_DIR / file_name)
            count = min(options.photos, len(rows))
            for place in np.linspace(0, len(rows) - 1, count).astype(int):
                row = rows[place]
                content = (folder / row["file_name"]).read_bytes()
                start = time.perf_counter()
                reply = client.post("/api/checks", files={"photo": ("photo", content)})
                times.append(time.perf_counter() - start)
                reply.raise_for_status()
                answers = {answer["model"]: answer for answer in reply.json()["answers"]}
                for kind in KINDS:
                    score = float(row[f"new-{kind}"]) / temperatures[f"new-{kind}"]
                    same += is_same(answers[kind], score)
                    total += 1
    logger.info("[6.2] The same answer and confidence: %d of %d", same, total)
    middle, longest = statistics.median(times), max(times)
    logger.info("[6.2] One photo: %.2f s in the middle, %.2f s at most", middle, longest)
    logger.info("RESULT: %s", "the server is right" if same == total else "NOT THE SAME")
    return 0 if same == total else 1


if __name__ == "__main__":
    sys.exit(main())
