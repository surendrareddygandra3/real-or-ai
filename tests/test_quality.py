import numpy as np
from PIL import Image

from src.data.drawings import DRAWING, PHOTO, drawing_scores
from src.data.quality import find_reason, fine_detail, measure


def noise(low=60, high=200, size=256):
    values = np.random.default_rng(1).integers(low, high, (size, size, 3), dtype=np.uint8)
    return values


def numbers(**changes):
    return {"problem": "", "sharpness": "900", "frame": "0", **changes}


def test_sharp_image_has_a_higher_number_than_a_blurred_one():
    sharp = Image.fromarray(noise())
    blurred = sharp.resize((16, 16)).resize((256, 256))
    assert measure(sharp)["sharpness"] > 10 * measure(blurred)["sharpness"]


def test_black_frame_is_found_on_every_side():
    for turn in range(4):
        framed = noise()
        framed[:10] = 0
        assert measure(Image.fromarray(np.rot90(framed, turn)))["frame"] == 1


def test_dark_background_is_not_a_frame():
    dark = np.zeros((256, 256, 3), dtype=np.uint8)
    dark[80:200, 90:170] = noise()[80:200, 90:170]  # a light object in the middle
    assert measure(Image.fromarray(dark))["frame"] == 0
    assert measure(Image.fromarray(noise()))["frame"] == 0
    assert measure(Image.new("RGB", (256, 256)))["frame"] == 0


def test_each_bad_image_gets_its_reason():
    assert find_reason(numbers(), drawing=0.1) is None
    assert find_reason(numbers(problem="cannot open", sharpness="", frame=""), 0.1) == "damaged"
    assert find_reason(numbers(sharpness="20"), 0.1) == "almost empty"
    assert find_reason(numbers(frame="1"), 0.1) == "black frame"
    assert find_reason(numbers(), drawing=0.99) == "drawing"


def test_image_that_matches_a_drawing_sentence_gets_a_high_score():
    sentences = np.eye(len(PHOTO) + len(DRAWING))
    photo, drawing = sentences[0], sentences[-1]
    scores = drawing_scores(np.stack([photo, drawing]), sentences)
    assert scores[0] < 0.01
    assert scores[1] > 0.99


def test_enlarged_photos_have_weaker_finest_details():
    sharp = Image.fromarray(noise())
    enlarged = sharp.resize((128, 128)).resize((256, 256), Image.Resampling.BICUBIC)
    assert len(fine_detail(sharp)) == 16
    assert fine_detail(enlarged)[-1] < fine_detail(sharp)[-1] - 1
