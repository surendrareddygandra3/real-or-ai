"""Tests for the history: saving, searching, opening and deleting, only for the owner."""

import os
import sqlite3
import time
from contextlib import closing
from io import BytesIO

import numpy as np
import pytest
from conftest import PERSON
from fastapi.testclient import TestClient
from PIL import Image

from backend import photo_check
from backend.database import Check, open_database
from backend.history import NO_CHECK, PAGE_SIZE
from backend.photo_check import clean_file_name
from src.light.checker import to_answer


class BrightnessModel:
    """A stand-in: bright photos are AI, dark ones are real."""

    def scores(self, photos):
        return (photos.mean(axis=(1, 2, 3)) - 128) / 20

    def check(self, pixels):
        return to_answer(float(self.scores(pixels[None])[0]))


@pytest.fixture
def server(start_server):
    models = {"cnn": BrightnessModel(), "hybrid": BrightnessModel()}
    return start_server(models, log_in=True)


@pytest.fixture
def other_user(server):
    client = TestClient(server.app)
    client.post("/api/accounts", json=PERSON | {"email": "ravi@example.com"}).raise_for_status()
    return client


@pytest.fixture
def folder(tmp_path):
    return tmp_path / "photos"


def make_photo(colour="white", size=(400, 300), kind="JPEG", **details):
    file = BytesIO()
    Image.new("RGB", size, colour).save(file, kind, **details)
    return file.getvalue()


def check(server, name="photo.jpg", content=None):
    reply = server.post("/api/checks", files={"photo": (name, content or make_photo())})
    assert reply.status_code == 200
    return reply.json()


def names(server, **search):
    return [row["file_name"] for row in server.get("/api/checks", params=search).json()["checks"]]


def test_a_check_is_saved_and_can_be_opened_again(server):
    new = check(server, "tree.jpg")
    history = server.get("/api/checks").json()
    assert history["total"] == 1
    row = history["checks"][0]
    assert (row["id"], row["file_name"], row["answer"]) == (new["id"], "tree.jpg", "ai")
    opened = server.get(f"/api/checks/{new['id']}").json()
    del new["milliseconds"]
    assert opened == new
    assert opened["checked_at"].endswith("Z")  # the website must know that this is UTC


def test_search_by_name_and_answer(server):
    for name, colour in [
        ("Tree 1.jpg", "white"),
        ("house_100%.jpg", "black"),
        ("TREE.png", "black"),
    ]:
        check(server, name, make_photo(colour))
    assert names(server) == ["TREE.png", "house_100%.jpg", "Tree 1.jpg"]  # newest first
    assert names(server, search=" tree ") == ["TREE.png", "Tree 1.jpg"]
    assert names(server, answer="real") == ["TREE.png", "house_100%.jpg"]
    assert names(server, search="tree", answer="ai") == ["Tree 1.jpg"]
    assert names(server, search="%") == ["house_100%.jpg"]  # not everything
    assert names(server, search="' OR 1=1 --") == []
    assert server.get("/api/checks", params={"answer": "other"}).status_code == 422


def test_a_long_history_has_pages(server):
    content = make_photo()
    for number in range(PAGE_SIZE + 3):
        check(server, f"{number}.jpg", content)
    assert server.get("/api/checks").json()["total"] == PAGE_SIZE + 3
    assert names(server)[0] == f"{PAGE_SIZE + 2}.jpg"
    assert names(server, page=2) == ["2.jpg", "1.jpg", "0.jpg"]
    assert names(server, page=3) == []


def test_nobody_can_reach_the_checks_of_another_user(server, other_user, folder):
    address = f"/api/checks/{check(server)['id']}"
    visitor = TestClient(server.app)
    for path in (address, f"{address}/photo", f"{address}/areas/cnn"):
        reply = other_user.get(path)
        assert (reply.status_code, reply.json()["detail"]) == (404, NO_CHECK)
        assert reply.json() == other_user.get(path.replace(address[-32:], "0" * 32)).json()
        assert visitor.get(path).status_code == 401
        assert server.get(path).status_code == 200
    assert other_user.delete(address).status_code == 404
    assert visitor.delete(address).status_code == visitor.delete("/api/checks").status_code == 401
    assert names(other_user) == []
    assert other_user.delete("/api/checks").status_code == 204  # deletes only the own checks
    assert names(server) == ["photo.jpg"]
    assert len(list(folder.iterdir())) == 2


def test_deleting_a_check_deletes_its_photo(server, folder):
    first, second = check(server, "a.jpg"), check(server, "b.jpg")
    address = f"/api/checks/{first['id']}"
    assert server.delete(address).status_code == 204
    for path in (address, f"{address}/photo", f"{address}/areas/cnn"):
        assert server.get(path).status_code == 404
    assert server.delete(address).status_code == 404
    assert names(server) == ["b.jpg"]
    assert {file.stem[:32] for file in folder.iterdir()} == {second["id"]}


def test_delete_the_whole_history(server, folder):
    for _ in range(3):
        check(server)
    assert server.delete("/api/checks").status_code == 204
    assert server.get("/api/checks").json()["total"] == 0
    assert list(folder.iterdir()) == []


def test_a_check_stays_if_its_photo_cannot_be_deleted(server, monkeypatch):
    new = check(server)
    with monkeypatch.context() as patch:
        patch.setattr(server.app.state.photos, "delete", lambda _: (_ for _ in ()).throw(OSError()))
        assert server.delete(f"/api/checks/{new['id']}").status_code == 503
    assert names(server) == ["photo.jpg"]
    assert server.delete(f"/api/checks/{new['id']}").status_code == 204


def test_the_saved_photo_is_smaller_and_has_no_hidden_details(server, folder):
    details = Image.Exif()
    details[0x010F] = "SecretCamera"
    details.get_ifd(0x8825)[1] = "N"  # a part of the place
    content = make_photo(size=(3000, 2000), exif=details, comment=b"SecretNote")
    assert b"SecretCamera" in content and b"SecretNote" in content
    new = check(server, content=content)
    reply = server.get(f"/api/checks/{new['id']}/photo")
    assert reply.headers["content-type"] == "image/jpeg"
    assert reply.headers["cache-control"] == "no-store"
    saved = Image.open(BytesIO(reply.content))
    assert max(saved.size) == 1280
    assert len(saved.getexif()) == 0
    for file in folder.iterdir():
        assert b"Secret" not in file.read_bytes()


def test_a_turned_photo_is_saved_the_right_way_up(server):
    details = Image.Exif()
    details[0x0112] = 6  # the phone was held upright
    new = check(server, content=make_photo(size=(600, 400), exif=details))
    saved = Image.open(BytesIO(server.get(f"/api/checks/{new['id']}/photo").content))
    assert saved.size == (400, 600)


def test_a_wrong_file_is_not_saved(server, folder):
    assert server.post("/api/checks", files={"photo": ("a.jpg", b"text")}).status_code == 422
    assert names(server) == []
    assert list(folder.iterdir()) == []


def test_no_photo_stays_if_the_check_cannot_be_saved(server, folder, monkeypatch):
    monkeypatch.setattr(photo_check, "Check", None)
    with pytest.raises(TypeError):
        server.post("/api/checks", files={"photo": ("a.jpg", make_photo())})
    assert list(folder.iterdir()) == []


@pytest.mark.parametrize(
    ("name", "clean"),
    [
        ("photo.jpg", "photo.jpg"),
        ("C:\\Users\\me\\photo.jpg", "photo.jpg"),
        ("../../photo.jpg", "photo.jpg"),
        ("a\x00b\n.jpg", "ab.jpg"),
        ("ఫోటో.jpg", "ఫోటో.jpg"),
        ("x" * 500, "x" * 120),
        ("", "photo"),
        (None, "photo"),
    ],
)
def test_file_names_are_cleaned(name, clean):
    assert clean_file_name(name) == clean


def test_photos_without_a_check_are_deleted_at_the_start(server, start_server, folder):
    new = check(server)
    for name, age in [("0" * 32, 7200), ("1" * 32, 0)]:
        (folder / f"{name}.jpg").write_bytes(b"x")
        os.utime(folder / f"{name}.jpg", (time.time() - age,) * 2)
    for file in folder.glob(f"{new['id']}*"):
        os.utime(file, (time.time() - 7200,) * 2)
    start_server()
    left = {file.stem[:32] for file in folder.iterdir()}
    assert left == {new["id"], "1" * 32}  # a new photo could belong to a check that runs now


def test_the_colours_of_the_saved_photo_are_right(server):
    new = check(server, content=make_photo("orange"))
    saved = Image.open(BytesIO(server.get(f"/api/checks/{new['id']}/photo").content))
    assert np.abs(np.asarray(saved).mean(axis=(0, 1)) - (255, 165, 0)).max() < 4


def test_delete_an_account_with_everything_in_it(server, other_user, folder, tmp_path):
    mine, theirs = check(server, "mine.jpg"), check(other_user, "theirs.jpg")
    phone = TestClient(server.app)
    phone.post("/api/login", json=PERSON).raise_for_status()
    assert server.post("/api/account/delete", json={"password": "wrong-one"}).status_code == 403
    assert names(server) == ["mine.jpg"]

    reply = server.post("/api/account/delete", json={"password": PERSON["password"]})
    assert reply.status_code == 204
    assert server.get("/api/account").status_code == 401
    assert phone.get("/api/account").status_code == 401
    assert phone.post("/api/login", json=PERSON).status_code == 401
    assert {file.stem[:32] for file in folder.iterdir()} == {theirs["id"]}
    assert names(other_user) == ["theirs.jpg"]

    # The email is free again, and the new account does not see the old checks
    assert server.post("/api/accounts", json=PERSON).status_code == 201
    assert names(server) == []
    assert server.get(f"/api/checks/{mine['id']}").status_code == 404


def test_the_user_can_say_if_the_answer_was_right(server, other_user):
    address = f"/api/checks/{check(server)['id']}"
    assert server.get(address).json()["feedback"] is None
    for feedback in ("wrong", "right"):  # it can be changed
        assert server.put(f"{address}/feedback", json={"feedback": feedback}).status_code == 204
        assert server.get(address).json()["feedback"] == feedback
    assert server.put(f"{address}/feedback", json={"feedback": "maybe"}).status_code == 422
    assert other_user.put(f"{address}/feedback", json={"feedback": "wrong"}).status_code == 404
    assert server.get(address).json()["feedback"] == "right"


def test_a_database_from_an_older_version_still_opens(tmp_path):
    file = tmp_path / "old.db"
    open_database(file)
    with closing(sqlite3.connect(file)) as old:
        old.execute("ALTER TABLE checks DROP COLUMN feedback")
        old.execute("INSERT INTO users VALUES (1, 'Asha', 'a@example.com', '', '', '2026-12-01')")
        old.execute(
            "INSERT INTO checks (id, user_id, created_at, file_name, width, height, answer,"
            " reason, answers, areas) VALUES ('one', 1, '2026-12-01 10:00:00', 'tree.jpg', 400,"
            " 300, 'ai', '', '[]', '{}')"
        )
        old.commit()
    for _ in range(2):  # the second time, the column is already there
        with open_database(file)() as database:
            saved = database.get(Check, "one")
            assert (saved.file_name, saved.feedback) == ("tree.jpg", None)
