from collections import defaultdict

import pytest
from PIL import Image

import scripts.prepare_images as prepare_images
from src.data.photo import load_image, make_square
from src.data.prepare import (
    HIDDEN_TOOL,
    find_copies,
    find_file_problem,
    find_hidden_groups,
    fingerprint,
    prepared_name,
    save_image,
    split_groups,
)
from src.data.sources import Source, read_good_sources, read_sources, write_sources


def source(file_name, label="real", tool="COCO"):
    return Source(file_name, label, tool, "https://example.com", "not stated")


def pattern(shift=0, size=(640, 480)):
    """A picture with big shapes, so that its fingerprint is clear."""
    image = Image.new("RGB", size, "white")
    image.paste("navy", (60 + shift, 60, 300 + shift, 260))
    image.paste("orange", (350, 200 + shift // 2, 600, 460))
    return image


def test_sources_are_saved_and_loaded(tmp_path):
    rows = [source("real/coco-00002.jpg"), source("ai/coco-00001-sdxl.jpg", "ai", "SDXL")]
    write_sources(rows, tmp_path / "sources.csv")
    assert read_sources(tmp_path / "sources.csv") == sorted(rows, key=lambda s: s.file_name)


def test_wrong_label_and_repeated_image_are_refused(tmp_path):
    with pytest.raises(ValueError, match="Use real or ai"):
        source("real/a-1.jpg", label="fake")
    write_sources([source("real/a-1.jpg")] * 2, tmp_path / "sources.csv")
    with pytest.raises(ValueError, match="more than once"):
        read_sources(tmp_path / "sources.csv")


def test_left_out_images_are_not_used(tmp_path):
    write_sources([source("real/a-1.jpg"), source("real/a-2.jpg")], tmp_path / "sources.csv")
    (tmp_path / "left_out.csv").write_text("file_name,reason\nreal/a-1.jpg,drawing\n", "utf-8")
    kept = read_good_sources(tmp_path / "sources.csv", tmp_path / "left_out.csv")
    assert [s.file_name for s in kept] == ["real/a-2.jpg"]


def test_real_and_ai_image_of_one_scene_share_a_group():
    assert source("real/coco-00012.jpg").group == source("ai/coco-00012-sdxl.jpg", "ai").group
    assert source("real/coco-00012.jpg").group != source("real/face-00012.jpg").group


def test_images_become_square_and_small_ones_are_refused():
    assert make_square(pattern()).size == (384, 384)
    assert make_square(pattern(size=(256, 300))).size == (384, 384)
    with pytest.raises(ValueError, match="too small"):
        make_square(pattern(size=(640, 200)))


def test_damaged_image_is_refused(tmp_path):
    path = tmp_path / "damaged.jpg"
    pattern().save(path)
    path.write_bytes(path.read_bytes()[:2000])
    with pytest.raises(OSError):
        load_image(path)


def test_photo_is_turned_the_right_way_up_and_hidden_details_are_removed(tmp_path):
    exif = Image.Exif()
    exif[0x0112] = 6  # "turn 90 degrees", as phones save it
    exif[0x010F] = "Camera maker"
    pattern().save(tmp_path / "phone.jpg", exif=exif, icc_profile=b"profile")

    image = load_image(tmp_path / "phone.jpg")
    assert image.size == (480, 640)
    save_image(image, tmp_path / "clean.jpg")
    with Image.open(tmp_path / "clean.jpg") as clean:
        assert clean.format == "JPEG"
        assert not clean.getexif()
        assert "icc_profile" not in clean.info


def test_every_prepared_file_gets_the_same_form(tmp_path, monkeypatch):
    monkeypatch.setattr(prepare_images, "ORIGINAL_DIR", tmp_path)
    (tmp_path / "ai").mkdir()
    pattern(size=(1792, 1024)).save(tmp_path / "ai" / "a-1.png")
    pattern().convert("L").save(tmp_path / "ai" / "a-2.jpg", quality=30)
    for name in ("ai/a-1.png", "ai/a-2.jpg"):
        assert prepare_images.prepare(name, tmp_path / "out") is None
        assert (tmp_path / "out" / prepared_name(name)).exists()
    assert "a-3.png" in prepare_images.prepare("ai/a-3.png", tmp_path / "out")


def test_file_with_another_form_is_noticed(tmp_path):
    path = tmp_path / "x.jpg"
    pattern(size=(384, 384)).save(path, quality=80)
    assert find_file_problem(path) == "wrong JPG quality"
    pattern(size=(384, 384)).save(path, quality=95, subsampling=0, comment=b"made by a tool")
    assert "hidden data" in find_file_problem(path)
    pattern(size=(400, 384)).save(path)
    assert "wrong form" in find_file_problem(path)


def test_copies_are_found_and_the_first_is_kept(tmp_path):
    pattern().save(tmp_path / "copy.jpg", quality=40)  # like a photo sent in a chat
    images = [pattern(), pattern(shift=200), load_image(tmp_path / "copy.jpg")]
    assert find_copies([fingerprint(i) for i in images], images.__getitem__) == {2: 0}


def test_different_images_with_similar_fingerprints_are_not_copies():
    images = [pattern(), Image.eval(pattern(), lambda value: value // 3)]
    assert find_copies([5, 5], images.__getitem__) == {}


def test_split_keeps_scenes_together_and_every_tool_in_every_part():
    rows = []
    for number in range(60):
        tool = ("sdxl", "dalle3")[number % 2]
        rows += [
            source(f"real/coco-{number:05d}.jpg"),
            source(f"ai/coco-{number:05d}-{tool}.jpg", "ai", tool),
        ]
    split_of = split_groups(rows, set())
    assert split_of == split_groups(list(reversed(rows)), set())  # the same result every time

    tools, sizes = defaultdict(set), defaultdict(int)
    for row in rows:
        tools[split_of[row.group]].add(row.source_or_tool)
        sizes[split_of[row.group]] += 1
    assert all(found == {"COCO", "sdxl", "dalle3"} for found in tools.values())
    assert sizes["train"] == 84
    assert sizes["validation"] + sizes["test"] == 36


def test_hidden_tool_and_its_real_photos_stay_out_of_the_other_parts():
    rows = [source(f"real/coco-{number:05d}.png") for number in range(40)]
    rows += [source(f"ai/coco-{n:05d}-kandinsky.png", "ai", HIDDEN_TOOL) for n in range(10)]
    rows += [source(f"ai/coco-{n:05d}-flux.png", "ai", "Flux") for n in range(10, 40)]
    split_of = split_groups(rows, find_hidden_groups(rows))
    hidden = [row for row in rows if split_of[row.group] == "hidden"]
    assert {row.source_or_tool for row in hidden} == {"COCO", HIDDEN_TOOL}
    assert len(hidden) == 20

    # A real photo stays hidden, even when its partner of the hidden tool was left out
    kept = [row for row in rows if row.file_name != "ai/coco-00003-kandinsky.png"]
    assert split_groups(kept, find_hidden_groups(rows))["coco-00003"] == "hidden"
