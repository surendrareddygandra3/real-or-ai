"""Read and write data/sources.csv, the list of where every image came from."""

import csv
from dataclasses import asdict, dataclass
from pathlib import Path

from src.common.config import LEFT_OUT_FILE, SOURCES_COLUMNS, SOURCES_FILE

LABELS = ("real", "ai")


@dataclass(frozen=True)
class Source:
    """One image: its file, its label and where it came from."""

    file_name: str  # path inside data/original, such as real/coco-00012.jpg
    label: str
    source_or_tool: str
    link: str
    licence: str

    def __post_init__(self) -> None:
        """Refuse a wrong label early, because it would teach the models a wrong answer."""
        if self.label not in LABELS:
            raise ValueError(f"Label of {self.file_name} is '{self.label}'. Use real or ai.")

    @property
    def group(self) -> str:
        """Images about the same scene share a group, such as coco-00012."""
        return "-".join(Path(self.file_name).stem.split("-")[:2])


def write_sources(sources: list[Source], path: Path = SOURCES_FILE) -> None:
    """Save the list, sorted by file name so that Git shows only real changes."""
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, SOURCES_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(asdict(s) for s in sorted(sources, key=lambda s: s.file_name))


def read_sources(path: Path = SOURCES_FILE) -> list[Source]:
    """Load the list, and refuse a file that lists the same image twice."""
    with path.open(encoding="utf-8", newline="") as file:
        sources = [Source(**row) for row in csv.DictReader(file)]
    if len({s.file_name for s in sources}) != len(sources):
        raise ValueError(f"{path.name} lists the same image more than once")
    return sources


def read_good_sources(
    path: Path = SOURCES_FILE, left_out_path: Path = LEFT_OUT_FILE
) -> list[Source]:
    """Load the list without the images that the cleaning step left out."""
    with left_out_path.open(encoding="utf-8", newline="") as file:
        left_out = {row["file_name"] for row in csv.DictReader(file)}
    return [source for source in read_sources(path) if source.file_name not in left_out]
