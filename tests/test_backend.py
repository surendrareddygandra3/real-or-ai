"""Tests for the server. They use simple stand-ins, so no trained file is needed."""

import logging
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.main import create_app
from backend.photo_check import MOST_MEGABYTES, NOT_A_PHOTO, TOO_BIG, TOO_SMALL
from src.light.checker import to_answer


class FixedModel:
    """A stand-in that always gives the same score, and remembers what it saw."""

    def __init__(self, score):
        self.score = score
        self.seen = None

    def check(self, pixels):
        self.seen = pixels
        return to_answer(self.score)


@pytest.fixture
def models():
    return {"cnn": FixedModel(2.0), "hybrid": FixedModel(-1.0)}


@pytest.fixture
def server(models):
    with TestClient(create_app(models)) as client:
        yield client


def photo(size=(400, 300), kind="JPEG", **details):
    file = BytesIO()
    Image.effect_noise(size, 80).convert("RGB").save(file, kind, **details)
    return file.getvalue()


def send(server, content, name="photo.jpg"):
    return server.post("/api/checks", files={"photo": (name, content)})


@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP"])
def test_both_answers_come_back(server, models, kind):
    reply = send(server, photo(kind=kind))
    assert reply.status_code == 200
    assert reply.json()["main"]["answer"] == "not_sure"  # the stand-ins disagree
    first, second = reply.json()["answers"]
    assert (first["name"], first["answer"], first["best_in_our_tests"]) == ("Model 1", "ai", True)
    assert (second["name"], second["answer"], second["best_in_our_tests"]) == (
        "Model 2",
        "real",
        False,
    )
    assert first["confidence"] == pytest.approx(0.8808, abs=1e-3)
    assert models["cnn"].seen.shape == (3, 320, 320)


def test_the_main_answer_is_sent(server, models):
    models["hybrid"].score = 1.0
    main = send(server, photo()).json()["main"]
    assert (main["answer"], main["tip"]) == ("ai", None)
    assert main["confidence"] == pytest.approx(0.8808, abs=1e-3)  # of the best model


@pytest.mark.parametrize(
    ("content", "status", "message"),
    [
        (b"this is a text", 422, NOT_A_PHOTO),
        (b"", 422, NOT_A_PHOTO),
        (photo()[:3000], 422, NOT_A_PHOTO),  # only a part of a photo
        (photo((100, 100)), 422, TOO_SMALL),
        (b"x" * (MOST_MEGABYTES * 1024 * 1024 + 1), 413, TOO_BIG),
    ],
    ids=["text", "empty", "damaged", "small", "big"],
)
def test_a_wrong_file_gets_a_clear_message(server, content, status, message):
    reply = send(server, content)
    assert (reply.status_code, reply.json()["detail"]) == (status, message)


def test_a_photo_must_be_sent(server):
    assert server.post("/api/checks").status_code == 422


def test_the_name_of_the_photo_is_not_logged(server, caplog):
    with caplog.at_level(logging.INFO, logger="backend"):
        send(server, photo(), name="my-private-holiday.jpg")
    assert "Checked a photo" in caplog.text
    assert "holiday" not in caplog.text


def test_the_server_says_that_it_is_ready(server):
    assert server.get("/api/health").json() == {"status": "ok"}
    assert "test page" in server.get("/").text
