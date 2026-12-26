import numpy as np
from PIL import Image

from src.common.config import PROJECT_ROOT
from src.data.real_life import (
    FOLDERS,
    list_files,
    make_folders,
    match_copies,
    read_fingerprint,
    read_prompts,
)


def photo(seed, size=(900, 1200)):
    small = np.random.default_rng(seed).integers(0, 255, (12, 9, 3), dtype=np.uint8)
    return Image.fromarray(small).resize(size, Image.Resampling.BICUBIC)


def test_whatsapp_copy_is_matched_with_its_original(tmp_path):
    originals = []
    for seed in range(5):
        photo(seed).save(tmp_path / f"{seed}.png")
        originals.append(read_fingerprint(tmp_path / f"{seed}.png")[0])
    photo(3).resize((600, 800)).save(tmp_path / "copy.jpg", quality=50)
    photo(99).save(tmp_path / "stranger.jpg")
    copies = [read_fingerprint(tmp_path / name)[0] for name in ("copy.jpg", "stranger.jpg")]
    assert match_copies(originals, copies) == [3, None]
    assert match_copies([], copies) == [None, None]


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


def test_guide_has_five_prompts_for_each_type():
    prompts = read_prompts(PROJECT_ROOT / "docs" / "real-life-set.md")
    assert len(prompts) == len(set(prompts.values())) == 50
    assert "living room" in prompts["01-home-1"]
    assert "puddle" in prompts["10-random-5"]
