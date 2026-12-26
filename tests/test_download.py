import io

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from PIL import Image

import scripts.get_images as get_images
from scripts.choose_images import name_by_scene
from src.data.choose import asks_for_photo, choose_rows, same_text
from src.data.huggingface import read_images, row_link, split_link
from src.data.sources import Source


def picture(color="navy"):
    buffer = io.BytesIO()
    Image.new("RGB", (300, 300), color).save(buffer, "PNG")
    return buffer.getvalue()


def source(row, file_name=None):
    link = row_link("a/b", "v1", "data/x.parquet", row)
    return Source(file_name or f"real/coco-{row:06d}.png", "real", "COCO", link, "CC0")


@pytest.fixture
def folders(tmp_path, monkeypatch):
    """Use temporary folders, so that tests never touch the real images."""
    monkeypatch.setattr(get_images, "ORIGINAL_DIR", tmp_path / "original")
    monkeypatch.setattr(get_images, "DOWNLOAD_DIR", tmp_path / "download")
    return tmp_path


def test_link_gives_back_the_same_place():
    place = ("a/b", "v1", "data/sd15/x-1.parquet", 7)
    assert split_link(row_link(*place)) == place


def test_only_descriptions_of_safe_photos_are_accepted():
    assert asks_for_photo("Photo of a red bus in the rain")
    assert not asks_for_photo("Oil painting of a red bus")
    assert not asks_for_photo("Photo of a toy bus, 3D render")
    assert not asks_for_photo(None)


def test_small_differences_in_a_description_do_not_matter():
    assert same_text('"Photo of a  Bus!') == same_text("photo of a bus")


def test_best_files_are_used_first_and_a_scene_is_not_used_too_often():
    files = {
        "poor": {0: "cat"},
        "good": {0: "dog", 1: "dog", 2: "dog", 3: "bus", 4: "tree"},
    }
    chosen = choose_rows(files, {"poor": 100, "good": 100}, target=5, most=2)
    assert [(file, row) for file, row, _ in chosen] == [
        ("good", 0),
        ("good", 1),
        ("good", 3),
        ("good", 4),
        ("poor", 0),
    ]


def test_too_few_images_gives_a_clear_error():
    with pytest.raises(ValueError, match="Only 1 of 3"):
        choose_rows({"a": {0: "cat"}}, {"a": 1}, target=3, most=1)


def test_images_of_one_scene_share_a_group():
    names = [
        n for n, _, _ in name_by_scene([("f", 0, "cat"), ("f", 5, "dog"), ("f", 9, "cat")], "x")
    ]
    assert names == ["ai/x-000001-1", "ai/x-000002-1", "ai/x-000001-2"]
    groups = [source(0, f"{name}.png").group for name in names]
    assert groups[0] == groups[2] != groups[1]


@pytest.mark.parametrize("as_struct", [True, False])
def test_chosen_rows_are_read_from_both_kinds_of_files(tmp_path, as_struct):
    pictures = [picture(color) for color in ("red", "green", "blue")] * 20
    values = [{"bytes": p, "path": None} for p in pictures] if as_struct else pictures
    pq.write_table(pa.table({"image": values}), tmp_path / "x.parquet")
    assert dict(read_images(tmp_path / "x.parquet", {1, 50})) == {1: pictures[1], 50: pictures[50]}


def test_images_are_saved_damaged_ones_are_left_out_and_the_file_is_removed(folders, monkeypatch):
    package = folders / "x.parquet"
    pq.write_table(pa.table({"image": [picture(), b"not an image", picture("red")]}), package)
    monkeypatch.setattr(get_images, "download_file", lambda *_: package)
    sources = [source(0), source(1), source(2)]
    assert len(get_images.find_missing(sources)) == 1

    bad = get_images.get_file(("a/b", "v1", "data/x.parquet"), {0: sources[0], 1: sources[1]})
    assert bad == 1
    assert not package.exists()
    assert (folders / "original" / sources[0].file_name).read_bytes() == picture()
    # The second run asks only for what is still missing
    [rows] = get_images.find_missing(sources).values()
    assert set(rows) == {1, 2}
    assert get_images.report(sources) == 2
