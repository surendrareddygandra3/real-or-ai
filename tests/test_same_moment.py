"""Things that do not fit together, at the same moment. Found with scripts/break_app.py."""

import json
from pathlib import Path

import pytest
from conftest import PERSON
from sqlalchemy import event
from test_history import check, make_photo
from test_history import server as server  # the same server, with models that need no time

from backend import photo_store
from backend.accounts import LOG_IN_FIRST
from backend.database import Check, User
from backend.safety import DELETED, WRONG_REQUEST


@pytest.mark.parametrize("field", ["name", "email", "password"])
def test_a_broken_letter_is_refused(server, field):
    # json.dumps writes the broken letter as text, as a browser does
    form = json.dumps(PERSON | {"email": "new@example.com", field: "half an emoji \ud800"})
    reply = server.post("/api/accounts", content=form, headers={"Content-Type": "application/json"})
    assert (reply.status_code, reply.json()["detail"]) == (422, WRONG_REQUEST)


def test_an_account_can_be_deleted_while_its_photo_is_checked(server, tmp_path, monkeypatch):
    save = server.app.state.photos.save

    def delete_account_and_save(*values):
        with server.app.state.database() as database:
            database.delete(database.query(User).one())
            database.commit()
        save(*values)

    monkeypatch.setattr(server.app.state.photos, "save", delete_account_and_save)
    reply = server.post("/api/checks", files={"photo": ("a.jpg", make_photo())})
    assert (reply.status_code, reply.json()["detail"]) == (401, LOG_IN_FIRST)
    assert not list((tmp_path / "photos").iterdir())


def test_two_requests_can_delete_the_same_check(server, monkeypatch):
    for name in ("a.jpg", "b.jpg"):
        check(server, name)
    remove = server.app.state.photos.delete

    def the_other_request_is_faster(check_id):
        with server.app.state.database() as database:
            database.query(Check).delete()
            database.commit()
        remove(check_id)

    monkeypatch.setattr(server.app.state.photos, "delete", the_other_request_is_faster)
    assert server.delete("/api/checks").status_code == 204
    assert server.get("/api/checks").json()["total"] == 0


def test_a_photo_that_is_still_open_is_deleted_a_moment_later(tmp_path, monkeypatch):
    file, tries, unlink = tmp_path / "a.jpg", [], Path.unlink
    file.write_bytes(b"photo")

    def busy_two_times(self, **options):
        tries.append(self)
        if len(tries) < 3:
            raise PermissionError
        unlink(self, **options)

    monkeypatch.setattr(photo_store, "DELETE_WAIT", 0)
    monkeypatch.setattr(Path, "unlink", busy_two_times)
    photo_store.delete_file(file)
    assert len(tries) == 3
    assert not file.exists()


def test_feedback_for_a_check_that_was_just_deleted(server):
    new = check(server)

    def delete_first(session, *_):
        if session.dirty:
            session.connection().exec_driver_sql("DELETE FROM checks")

    sessions = server.app.state.database
    event.listen(sessions, "before_flush", delete_first)
    reply = server.put(f"/api/checks/{new['id']}/feedback", json={"feedback": "right"})
    event.remove(sessions, "before_flush", delete_first)
    assert (reply.status_code, reply.json()["detail"]) == (404, DELETED)
