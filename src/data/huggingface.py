"""Read lists and images from collections on the Hugging Face website."""

from collections.abc import Iterator
from pathlib import Path

import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem, hf_hub_download

WEBSITE = "https://huggingface.co/datasets/"
READ_SIZE = 2**18  # bytes per request. Small, because the lists are small


def list_files(dataset: str, version: str, folder: str) -> dict[str, int]:
    """Return the files of one folder with their sizes in bytes."""
    found = HfFileSystem().find(f"datasets/{dataset}@{version}/{folder}", detail=True)
    return {
        # Keep only the part after the collection's name and version
        name.split("/", 3)[3]: info["size"]
        for name, info in sorted(found.items())
        if name.endswith(".parquet")
    }


def read_list(dataset: str, version: str, file: str, columns: list[str]) -> list[dict]:
    """Read some columns of a file on the website, without downloading its images."""
    address = f"datasets/{dataset}@{version}/{file}"
    with HfFileSystem().open(address, block_size=READ_SIZE) as handle:
        return pq.ParquetFile(handle, pre_buffer=False).read(columns=columns).to_pylist()


def row_link(dataset: str, version: str, file: str, row: int) -> str:
    """Return a link to the exact file and row that hold one image."""
    return f"{WEBSITE}{dataset}/blob/{version}/{file}#row={row}"


def split_link(link: str) -> tuple[str, str, str, int]:
    """Return the dataset, version, file and row of a link made by row_link."""
    place, row = link.removeprefix(WEBSITE).split("#row=")
    dataset, rest = place.split("/blob/")
    version, file = rest.split("/", 1)
    return dataset, version, file, int(row)


def download_file(dataset: str, version: str, file: str, folder: Path) -> Path:
    """Download one file of a collection. The library checks that it is complete."""
    return Path(
        hf_hub_download(dataset, file, repo_type="dataset", revision=version, local_dir=folder)
    )


def read_images(path: Path, rows: set[int]) -> Iterator[tuple[int, bytes]]:
    """Yield the chosen rows of a downloaded file as (row, image exactly as stored)."""
    row = 0
    with pq.ParquetFile(path) as file:
        # Small steps, because some files hold 1.5 GB of images
        for batch in file.iter_batches(batch_size=16, columns=["image"]):
            for image in batch.column(0):
                if row in rows:
                    value = image.as_py()
                    yield row, value["bytes"] if isinstance(value, dict) else value
                row += 1
