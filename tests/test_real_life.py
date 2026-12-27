import numpy as np
from PIL import Image

from src.common.config import PROJECT_ROOT
from src.data.real_life import (
    FOLDERS,
    compress,
    list_files,
    make_folders,
    read_fingerprint,
    read_prompts,
)


def photo(seed, size=(900, 1200)):
    small = np.random.default_rng(seed).integers(0, 255, (12, 9, 3), dtype=np.uint8)
    return Image.fromarray(small).resize(size, Image.Resampling.BICUBIC)


def test_compressed_copy_is_small_and_shows_the_same_picture(tmp_path):
    original = photo(3, size=(3000, 4000))
    original.save(tmp_path / "original.png")
    (tmp_path / "copy.jpg").write_bytes(compress(original))
    with Image.open(tmp_path / "copy.jpg") as copy:
        assert copy.size == (1200, 1600)
    first, second = (read_fingerprint(tmp_path / n)[0] for n in ("original.png", "copy.jpg"))
    assert (first ^ second).bit_count() <= 4


def test_files_that_cannot_be_used_get_a_clear_reason(tmp_path):
    (tmp_path / "broken.jpg").write_bytes(b"not an image")
    (tmp_path / "phone.heic").write_bytes(b"iphone")
    photo(1, size=(100, 100)).save(tmp_path / "small.jpg")
    assert read_fingerprint(tmp_path / "broken.jpg")[0] is None
    assert "HEIC" in read_fingerprint(tmp_path / "phone.heic")[1]
    assert "too small" in read_fingerprint(tmp_path / "small.jpg")[1]


def test_making_folders_again_keeps_the_files(tmp_path):
    make_folders(tmp_path)
    (tmp_path / FOLDERS[0] / "a.jpg").write_bytes(b"x")
    (tmp_path / FOLDERS[0] / "desktop.ini").write_bytes(b"x")
    make_folders(tmp_path)
    assert [path.name for path in list_files(tmp_path)] == ["a.jpg"]


def test_new_exam_has_a_hundred_other_prompts():
    first = read_prompts(PROJECT_ROOT / "docs" / "real-life-set.md")
    second = read_prompts(PROJECT_ROOT / "docs" / "prompts-new-exam.md")
    assert len(second) == len(set(second.values())) == 100
    assert "10-random-10" in second
    assert not set(first.values()) & set(second.values())


def test_guide_has_five_prompts_for_each_type():
    prompts = read_prompts(PROJECT_ROOT / "docs" / "real-life-set.md")
    assert len(prompts) == len(set(prompts.values())) == 50
    assert "living room" in prompts["01-home-1"]
    assert "puddle" in prompts["10-random-5"]
