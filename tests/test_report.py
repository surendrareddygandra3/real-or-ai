"""Tests for the PDF report: always one page, with the right texts, and only for the owner."""

from datetime import datetime
from io import BytesIO
from urllib.parse import unquote

import numpy as np
import pytest
from conftest import PERSON
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfReader

from backend import report_page
from backend.report_page import (
    EDGE,
    NOTE_TOP,
    ModelPart,
    ReportContent,
    ReportPage,
    make_report,
    percent,
    shorten,
    write_time,
)
from src.light.checker import to_answer
from src.light.main_answer import TIP


class BrightnessModel:
    """A stand-in: bright photos are AI, dark ones are real."""

    def __init__(self):
        self.runs = 0

    def scores(self, photos):
        self.runs += 1
        return (photos.mean(axis=(1, 2, 3)) - 128) / 60

    def check(self, pixels):
        return to_answer(float(self.scores(pixels[None])[0]))


def make_content(size=(900, 600), **changes):
    grid = np.zeros((10, 10))
    grid[2, 3] = 1
    content = {
        "file_name": "photo.jpg",
        "checked_at": datetime(2026, 12, 28, 0, 6),
        "answer": "not_sure",
        "confidence": None,
        "reason": "Both models say the same, but the best model is not sure enough.",
        "tip": TIP,
        "models": [
            ModelPart("Model 1", "ai", 0.66, True, grid.tolist(), 0.41),
            ModelPart("Model 2", "real", 0.999, False, None, 0.99),
        ],
        "photo": Image.new("RGB", size, "teal"),
    }
    return ReportContent(**content | changes)


def read(report):
    pages = PdfReader(BytesIO(report)).pages
    assert len(pages) == 1
    return " ".join(pages[0].extract_text().split())


@pytest.mark.parametrize("size", [(600, 600), (1280, 256), (256, 1280), (960, 1280), (1280, 720)])
def test_every_shape_fits_on_the_page(size, monkeypatch):
    places = []
    draw = ReportPage.image

    def remember(self, file, x, y, width, height, **details):
        places.append((x, y, width, height))
        return draw(self, file, x, y, width, height, **details)

    ends = []
    write = ReportPage.write_text

    def remember_end(self, *args, **look):
        ends.append(write(self, *args, **look))
        return ends[-1]

    monkeypatch.setattr(ReportPage, "image", remember)
    monkeypatch.setattr(ReportPage, "write_text", remember_end)
    text = read(make_report(make_content(size, file_name="long name " * 12 + ".jpg")))
    assert "only proof" in text
    assert len(places) == 3
    for x, _, width, height in places:
        assert x >= EDGE and x + width <= 210 - EDGE + 0.01
        assert width / height == pytest.approx(size[0] / size[1], rel=0.01)  # not stretched
    top, *parts = places
    assert top[1] + top[3] < report_page.TABLE_TOP
    assert all(y + height < NOTE_TOP for _, y, _, height in parts)
    assert max(ends[:-1]) < NOTE_TOP < ends[-1] < 297 - EDGE / 2


def test_the_texts_are_right():
    text = read(make_report(make_content()))
    for part in (
        "Not sure",
        "best model is not sure enough",
        TIP,
        "photo.jpg",
        "28 December 2026, 12:06 AM",
        "Model 1 (best in our tests)",
        "66%",
        "it is 41% sure of this answer, not 66%",
        "Model 2: no single part made a real difference",
    ):
        assert part in text
    assert "100%" not in text


def test_a_clear_answer_shows_how_sure_it_is():
    text = read(make_report(make_content(answer="ai", confidence=0.829, tip=None)))
    assert "82% sure" in text
    assert TIP not in text


@pytest.mark.parametrize("name", ["నా ఫోటో.jpg", "मेरी तस्वीर.jpg", "我的照片.jpg", "사진 😀.jpg"])
def test_file_names_in_other_languages_work(name):
    assert make_report(make_content(file_name=name)).startswith(b"%PDF")


def test_the_report_also_works_without_the_fonts(monkeypatch):
    monkeypatch.setattr(report_page, "find_font", lambda _: None)
    assert "Not sure" in read(make_report(make_content(file_name="ఫోటో…é.jpg")))


def test_small_helpers():
    assert write_time(datetime(2027, 1, 5, 12, 0)) == "5 January 2027, 12:00 PM"
    assert write_time(datetime(2027, 1, 5, 15, 9)) == "5 January 2027, 3:09 PM"
    assert percent(0.999) == "99%"
    assert shorten("short.jpg") == "short.jpg"
    long = shorten("a" * 100 + ".jpg")
    assert len(long) == 60 and long.endswith("aaa.jpg") and "…" in long


@pytest.fixture
def server(start_server):
    return start_server({"cnn": BrightnessModel(), "hybrid": BrightnessModel()}, log_in=True)


def check(server, name="photo.jpg"):
    file = BytesIO()
    Image.new("RGB", (400, 300), "white").save(file, "JPEG")
    return server.post("/api/checks", files={"photo": (name, file.getvalue())}).json()


def test_download_a_report(server):
    new = check(server, "నా ఫోటో.jpg")
    address = f"/api/checks/{new['id']}/report"
    reply = server.get(address)
    assert reply.headers["content-type"] == "application/pdf"
    assert reply.headers["cache-control"] == "no-store"
    assert "Report - నా ఫోటో.pdf" in unquote(reply.headers["content-disposition"])
    text = read(reply.content)
    assert "AI-generated" in text
    assert f"{int(new['answers'][0]['confidence'] * 100)}%" in text

    # The important parts were saved, so the models do nothing the second time
    runs = server.app.state.models["cnn"].runs
    assert server.get(address).status_code == 200
    assert server.app.state.models["cnn"].runs == runs


def test_the_report_uses_the_time_zone_of_the_user(server):
    new = check(server)
    address = f"/api/checks/{new['id']}/report"
    utc = datetime.fromisoformat(new["checked_at"])
    assert write_time(utc) in read(server.get(address).content)
    india = read(server.get(address, params={"utc_minutes": 330}).content)
    assert write_time(datetime.fromtimestamp(utc.timestamp() + 330 * 60, utc.tzinfo)) in india
    assert server.get(address, params={"utc_minutes": 9999}).status_code == 422


def test_only_the_owner_gets_the_report(server):
    address = f"/api/checks/{check(server)['id']}/report"
    other = TestClient(server.app)
    assert other.get(address).status_code == 401
    other.post("/api/accounts", json=PERSON | {"email": "ravi@example.com"})
    assert other.get(address).status_code == 404


def test_a_deleted_photo_gives_a_clear_message(server):
    new = check(server)
    server.app.state.photos.delete(new["id"])
    assert server.get(f"/api/checks/{new['id']}/report").status_code == 404
