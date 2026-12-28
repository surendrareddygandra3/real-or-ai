"""Tests with files that users could send by mistake, or to make trouble."""

import errno
import random
import struct
import zipfile
import zlib
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from tiny_heic import TINY_HEIC

from backend import photo_check
from backend.photo_check import (
    MOST_BYTES,
    MOST_MEGABYTES,
    MOVING,
    NOT_A_PHOTO,
    NOT_SAVED,
    TOO_MANY_PIXELS,
    TOO_SMALL,
    open_photo,
)
from backend.safety import MOST_FORM_BYTES, UNEXPECTED, UPLOAD_TOO_BIG
from src.light.checker import to_answer


class FixedModel:
    def check(self, pixels):
        return to_answer(2.0)


@pytest.fixture
def server(start_server):
    return start_server({"cnn": FixedModel(), "hybrid": FixedModel()}, log_in=True)


def send(server, content, name="photo.jpg"):
    return server.post("/api/checks", files={"photo": (name, content)})


def save(kind, size=(400, 300), mode="RGB", **details):
    file = BytesIO()
    Image.effect_noise(size, 80).convert(mode).save(file, kind, **details)
    return file.getvalue()


def moving(kind):
    pictures = [Image.new("RGB", (300, 300), colour) for colour in ("red", "blue", "green")]
    file = BytesIO()
    pictures[0].save(file, kind, save_all=True, append_images=pictures[1:], duration=100)
    return file.getvalue()


def huge_png(width, height):
    """A small file that says it is a huge picture."""

    def part(name, data):
        check = zlib.crc32(name + data)
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", check)

    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    pixels = zlib.compress(bytes(1000))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", pixels) + part(b"IEND", b"")


def word_file():
    file = BytesIO()
    with zipfile.ZipFile(file, "w") as content:
        content.writestr("word/document.xml", "<document/>")
    return file.getvalue()


def test_an_iphone_photo_works(server):
    reply = send(server, TINY_HEIC, "IMG_0001.HEIC")
    assert reply.status_code == 200
    # Browsers cannot show HEIC, so the saved copy is a JPG with the right colours
    saved = server.get(f"/api/checks/{reply.json()['id']}/photo").content
    with Image.open(BytesIO(saved)) as photo:
        assert (photo.format, photo.size) == ("JPEG", (400, 300))
        left, right = photo.getpixel((50, 150)), photo.getpixel((350, 150))
    assert left[2] > 200 > 60 > left[0]
    assert right[0] > 200 > 60 > right[2]


@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP", "AVIF", "BMP", "GIF"])
def test_other_photo_formats_work(kind):
    assert open_photo(save(kind)).size == (400, 300)


def test_a_phone_photo_with_a_second_picture_inside_works():
    second = Image.new("RGB", (300, 300), "blue")
    content = save("MPO", save_all=True, append_images=[second])
    with Image.open(BytesIO(content)) as photo:
        assert (photo.format, photo.n_frames) == ("MPO", 2)
    assert open_photo(content).size == (400, 300)


@pytest.mark.parametrize("mode", ["L", "RGBA", "P", "CMYK", "1"])
def test_photos_with_other_colour_types_work(mode):
    photo = open_photo(save("JPEG" if mode == "CMYK" else "PNG", mode=mode))
    assert photo.mode == "RGB"


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b"%PDF-1.7 a text file with a wrong name", NOT_A_PHOTO),
        (word_file(), NOT_A_PHOTO),
        (b"\x00\x00\x00\x18ftypmp42" + bytes(500), NOT_A_PHOTO),
        (b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", NOT_A_PHOTO),
        (b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 400 400\n", NOT_A_PHOTO),
        (save("TIFF"), NOT_A_PHOTO),
        (TINY_HEIC[:300], NOT_A_PHOTO),
        (save("PNG")[:5000], NOT_A_PHOTO),
        (moving("GIF"), MOVING),
        (moving("WEBP"), MOVING),
        (moving("PNG"), MOVING),
        (save("PNG", (255, 900)), TOO_SMALL),
        (huge_png(9000, 9000), TOO_MANY_PIXELS),
        (huge_png(60_000, 60_000), TOO_MANY_PIXELS),
    ],
    ids="pdf word video svg eps tiff cut-heic cut-png gif webp apng small large bomb".split(),
)
def test_a_wrong_file_gets_a_clear_message(server, content, message):
    reply = send(server, content)
    assert reply.status_code in (413, 422)
    assert reply.json()["detail"] == message
    assert server.get("/api/checks").json()["total"] == 0


@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP", "AVIF", "GIF", "HEIF"])
def test_damaged_files_never_cause_an_unexpected_error(kind):
    content = TINY_HEIC if kind == "HEIF" else save(kind)
    change = random.Random(7)
    for _ in range(25):
        damaged = bytearray(content)
        for _ in range(change.choice([1, 5, 40])):
            damaged[change.randrange(len(damaged))] = change.randrange(256)
        try:
            open_photo(bytes(damaged))
        except photo_check.HTTPException as error:
            assert error.status_code in (413, 422)


def test_a_huge_upload_is_stopped_before_the_login(server):
    visitor = TestClient(server.app)
    reply = send(visitor, bytes(MOST_BYTES + 2 * 1024 * 1024))
    assert (reply.status_code, reply.json()["detail"]) == (413, UPLOAD_TOO_BIG)
    form = {"email": "a" * MOST_FORM_BYTES, "password": "x"}
    assert visitor.post("/api/login", json=form).status_code == 413


def test_a_huge_upload_without_a_size_is_stopped(server):
    def parts():
        yield b'--x\r\nContent-Disposition: form-data; name="photo"; filename="a.jpg"\r\n\r\n'
        for _ in range(MOST_MEGABYTES + 5):
            yield bytes(1024 * 1024)

    kind = {"content-type": "multipart/form-data; boundary=x"}
    assert server.post("/api/checks", content=parts(), headers=kind).status_code == 413
    kind = {"content-type": "application/json"}
    assert server.post("/api/login", content=parts(), headers=kind).status_code == 413


def test_a_full_storage_gives_a_clear_message(server, monkeypatch):
    def full(*_):
        raise OSError(errno.ENOSPC, "No space left")

    monkeypatch.setattr(server.app.state.photos, "save", full)
    reply = send(server, save("JPEG"))
    assert (reply.status_code, reply.json()["detail"]) == (507, NOT_SAVED)
    assert server.get("/api/checks").json()["total"] == 0


def test_an_unexpected_error_shows_no_technical_details(server, monkeypatch):
    def fail(_):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(server.app.state.models["cnn"], "check", fail)
    calm = TestClient(server.app, raise_server_exceptions=False, cookies=server.cookies)
    reply = send(calm, save("JPEG"))
    assert (reply.status_code, reply.json()) == (500, {"detail": UNEXPECTED})


def test_a_wrong_request_does_not_repeat_what_was_typed(server):
    reply = server.post("/api/login", json={"email": 5, "password": ["my-secret"]})
    assert reply.status_code == 422
    assert reply.json()["fields"] == ["email", "password"]
    assert "my-secret" not in reply.text
