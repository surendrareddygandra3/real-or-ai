"""Tests for the important areas of a photo. They use a simple stand-in for a model."""

from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from src.light.areas import CELLS, draw_areas, find_areas, mark, seen_square
from src.light.checker import prepare_image, to_answer


class CornerModel:
    """A stand-in that looks only at the brightness of the cell in row 2, column 7."""

    def __init__(self, direction=1):
        self.direction = direction

    def scores(self, photos):
        corner = photos[:, :, 64:96, 224:256].astype(float)
        return self.direction * (corner.mean(axis=(1, 2, 3)) - 100) / 50

    def check(self, pixels):
        return to_answer(float(self.scores(pixels[None])[0]))


WHITE = np.full((3, 320, 320), 255, np.uint8)


@pytest.mark.parametrize("direction", [1, -1])
def test_the_important_part_is_found(direction):
    areas = find_areas(CornerModel(direction), WHITE)
    grid = np.array(areas.grid)
    assert np.unravel_index(grid.argmax(), grid.shape) == (2, 7)
    assert grid.max() == 1
    assert grid[6:, :5].max() == 0
    assert areas.clear
    assert areas.confidence > 0.9 > areas.confidence_covered


def test_no_part_is_marked_when_nothing_matters():
    class AlwaysSame:
        def scores(self, photos):
            return np.full(len(photos), 1.0)

    areas = find_areas(AlwaysSame(), WHITE)
    assert not areas.clear
    assert np.max(areas.grid) == 0


def test_only_the_strongest_parts_are_marked():
    marked = mark(np.array([[10.0, 7.5, 4.9, -3.0]]), weakest=0.5)
    assert marked.tolist() == [[1.0, 0.5, 0.0, 0.0]]


def test_the_photo_is_not_changed():
    pixels = WHITE.copy()
    find_areas(CornerModel(), pixels)
    assert np.array_equal(pixels, WHITE)


@pytest.mark.parametrize("size", [(600, 600), (900, 600), (600, 1500)])
def test_the_square_is_the_part_that_the_models_see(size):
    left, top, wide, high = seen_square(*size)
    # Red only inside the square: the models must see red up to every edge
    photo = Image.new("RGB", size, "blue")
    box = [left * size[0], top * size[1], (left + wide) * size[0], (top + high) * size[1]]
    photo.paste("red", [round(value) for value in box])
    pixels = prepare_image(photo).astype(int)
    assert (pixels[0, 4:-4, 4:-4] > 200).all()
    bigger = Image.new("RGB", size, "red")
    bigger.paste("blue", [round(v) for v in np.array(box) + [12, 12, -12, -12]])
    assert (prepare_image(bigger)[0, 160, [0, -1]] > 150).all()


def test_only_the_important_part_gets_colour():
    grid = np.zeros((CELLS, CELLS))
    grid[0, 0] = 1
    photo = Image.new("RGB", (900, 600), "white")
    drawn = np.asarray(draw_areas(photo, grid.tolist()))
    assert (drawn[300:, 450:] == 255).all()
    assert drawn[60:90, 210:240, 1].mean() < 200
    assert np.asarray(photo).min() == 255


def test_the_server_sends_the_areas_of_one_model(start_server):
    models = {"cnn": CornerModel(), "hybrid": CornerModel(-1)}
    file = BytesIO()
    Image.new("RGB", (900, 600), "white").save(file, "PNG")
    server = start_server(models, log_in=True)
    check = server.post("/api/checks", files={"photo": ("photo.png", file.getvalue())}).json()
    address = f"/api/checks/{check['id']}/areas"
    result = server.get(f"{address}/hybrid").json()
    assert result["areas"]["name"] == "Model 2"
    assert np.shape(result["areas"]["grid"]) == (CELLS, CELLS)
    assert result["square"]["height"] == pytest.approx(320 / 384)
    # The saved photo gives the models exactly the same pixels as the original
    assert result["areas"]["confidence"] == check["answers"][1]["confidence"]
    assert server.get(f"{address}/other").status_code == 422

    # The second time, the saved result is used and the models do nothing
    server.get(f"{address}/cnn")
    models["hybrid"].scores = models["cnn"].scores = None
    assert server.get(f"{address}/hybrid").json() == result
