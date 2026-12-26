"""Download every image listed in data/sources.csv. Run it again to continue after a stop.

Run from the project folder: python -m scripts.get_images
"""

import io
import shutil
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from huggingface_hub.utils import disable_progress_bars
from PIL import Image

from src.common.config import DOWNLOAD_DIR, ORIGINAL_DIR
from src.common.logger import get_logger, setup_logging
from src.data.huggingface import download_file, list_files, read_images, split_link
from src.data.sources import Source, read_sources

logger = get_logger("scripts.get_images")

DOWNLOADS_AT_ONCE = 3
MAX_GB = 20  # agreed limit for the whole download
FREE_GB = 30  # free space needed on the laptop before starting

File = tuple[str, str, str]  # dataset, version, file


def save(source: Source, content: bytes) -> None:
    """Check that the image opens, then save it exactly as it was in the collection."""
    with Image.open(io.BytesIO(content)) as image:
        image.verify()
    path = ORIGINAL_DIR / source.file_name
    path.parent.mkdir(parents=True, exist_ok=True)
    # Save under another name first, so a stopped run never leaves half an image
    unfinished = path.with_suffix(".part")
    unfinished.write_bytes(content)
    unfinished.replace(path)


def get_file(file: File, wanted: dict[int, Source]) -> int:
    """Download one file, save the chosen images from it and remove the file. Return bad images."""
    path = download_file(*file, DOWNLOAD_DIR)
    bad = 0
    for row, content in read_images(path, set(wanted)):
        try:
            save(wanted[row], content)
        except (OSError, SyntaxError, TypeError) as error:
            bad += 1
            logger.warning("[3.1] Damaged: %s (%s)", wanted[row].file_name, error)
    path.unlink()  # only the chosen images are kept
    return bad


def find_missing(sources: list[Source]) -> dict[File, dict[int, Source]]:
    """Group the images that are not on the laptop yet by the file that holds them."""
    missing: dict[File, dict[int, Source]] = defaultdict(dict)
    for source in sources:
        if not (ORIGINAL_DIR / source.file_name).exists():
            *file, row = split_link(source.link)
            missing[tuple(file)][row] = source
    return missing


def report(sources: list[Source]) -> int:
    """Log what is on the laptop, compare it with the list and return how many are missing."""
    on_disk = {
        path.relative_to(ORIGINAL_DIR).as_posix()
        for label in ("real", "ai")
        for path in (ORIGINAL_DIR / label).glob("*")
    }
    listed = {source.file_name for source in sources}
    found = Counter((s.label, s.source_or_tool) for s in sources if s.file_name in on_disk)
    for (label, tool), count in sorted(found.items()):
        logger.info("[3.2] %-4s | %-20s | %d images", label, tool, count)
    logger.info(
        "[3.2] %d of %d images are here, %d missing, %d not in the list",
        len(listed & on_disk),
        len(listed),
        len(listed - on_disk),
        len(on_disk - listed),
    )
    return len(listed - on_disk)


def main() -> int:
    """Download what is missing, then compare the folder with the list."""
    setup_logging("get_images")
    disable_progress_bars()  # one clear line per file instead
    sources = read_sources()
    missing = find_missing(sources)
    if missing:
        all_sizes = {
            (*collection, name): size
            for collection in {file[:2] for file in missing}
            for name, size in list_files(*collection, "").items()
        }
        sizes = {file: all_sizes[file] / 1e9 for file in missing}
        total = sum(sizes.values())
        logger.info("[3.1] To download: %d files, %.1f GB", len(sizes), total)
        if total > MAX_GB or shutil.disk_usage(ORIGINAL_DIR).free / 1e9 < FREE_GB:
            logger.error("[3.1] Stopped: over %d GB, or too little free space", MAX_GB)
            return 1

        start, done = time.monotonic(), 0.0
        with ThreadPoolExecutor(DOWNLOADS_AT_ONCE) as pool:
            jobs = {pool.submit(get_file, file, rows): file for file, rows in missing.items()}
            for number, job in enumerate(as_completed(jobs), start=1):
                file = jobs[job]
                try:
                    job.result()
                except Exception as error:  # one bad file must not stop the others
                    logger.error("[3.1] Problem with %s: %s", file[2], error)
                    continue
                done += sizes[file]
                minutes = (time.monotonic() - start) / 60 * (total - done) / done
                logger.info(
                    "[3.1] File %d of %d | %.1f of %.1f GB | %d images | about %.0f min left",
                    number,
                    len(jobs),
                    done,
                    total,
                    len(missing[file]),
                    minutes,
                )
    if report(sources):
        logger.error("[3.1] Not complete. Run the same command again to continue")
        return 1
    logger.info("[3.1] Finished")
    return 0


if __name__ == "__main__":
    sys.exit(main())
