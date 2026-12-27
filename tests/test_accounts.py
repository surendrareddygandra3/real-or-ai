"""Tests for accounts: creating one, logging in and out, the recovery code, and attacks."""

import logging
import sqlite3
from datetime import timedelta

import pytest
from conftest import PERSON
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from backend.accounts import (
    COOKIE,
    EMAIL_USED,
    LOG_IN_FIRST,
    MOST_WRONG_TRIES,
    WRONG_CODE,
    WRONG_LOGIN,
)
from backend.database import Login, now
from backend.safety import WAIT_MINUTES, TryLimit
from backend.secret_values import (
    is_password,
    is_recovery_code,
    make_recovery_code,
    scramble_password,
    scramble_recovery_code,
)

NEW_PASSWORD = "blue-Chair-77"


@pytest.fixture
def server(start_server):
    return start_server()


def sign_up(server, **changes):
    return server.post("/api/accounts", json=PERSON | changes)


def log_in(server, email=PERSON["email"], password=PERSON["password"]):
    return server.post("/api/login", json={"email": email, "password": password})


def recover(server, code, email=PERSON["email"], password=NEW_PASSWORD):
    form = {"email": email, "recovery_code": code, "new_password": password}
    return server.post("/api/recover", json=form)


def other_browser(server):
    return TestClient(server.app)


def test_create_an_account_log_out_and_log_in(server):
    assert server.get("/api/account").status_code == 401
    reply = sign_up(server)
    assert reply.status_code == 201
    assert set(reply.json()) == {"name", "email", "recovery_code"}
    me = {"name": PERSON["name"], "email": PERSON["email"]}
    assert server.get("/api/account").json() == me
    assert server.post("/api/logout").status_code == 204
    assert server.get("/api/account").status_code == 401
    assert log_in(server).json() == me
    assert server.get("/api/account").json() == me


def test_the_old_login_key_is_useless_after_logging_out(server):
    sign_up(server)
    key = server.cookies[COOKIE]
    server.post("/api/logout")
    thief = other_browser(server)
    thief.cookies.set(COOKIE, key)
    assert thief.get("/api/account").status_code == 401


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"name": "   "}, "Enter your name"),
        ({"name": "a" * 61}, "too long"),
        ({"email": "asha"}, "email address"),
        ({"email": ""}, "email address"),
        ({"password": "short"}, "at least 8"),
        ({"password": "a" * 129}, "at most 128"),
        ({"password": "Password123"}, "easy to guess"),
        ({"password": "aaaaaaaaaa"}, "easy to guess"),
        ({"password": "Asha@example.com"}, "same as your email"),
    ],
)
def test_a_wrong_sign_up_gets_a_clear_message(server, changes, words):
    reply = sign_up(server, **changes)
    assert reply.status_code == 422
    assert words in reply.json()["detail"]
    assert COOKIE not in server.cookies


def test_one_email_gets_only_one_account(server):
    sign_up(server)
    reply = sign_up(other_browser(server), email=" ASHA@Example.com ")
    assert (reply.status_code, reply.json()["detail"]) == (409, EMAIL_USED)


def test_a_wrong_email_and_a_wrong_password_look_the_same(server):
    sign_up(server)
    wrong_password = log_in(server, password="something-else")
    wrong_email = log_in(server, email="nobody@example.com")
    assert wrong_password.status_code == wrong_email.status_code == 401
    assert wrong_password.json() == wrong_email.json() == {"detail": WRONG_LOGIN}


def test_nothing_secret_is_in_the_database_file(server, tmp_path):
    code = sign_up(server).json()["recovery_code"]
    key = server.cookies[COOKIE]
    content = (tmp_path / "test.db").read_bytes()
    assert PERSON["email"].encode() in content  # so the check really reads the right file
    for secret in (PERSON["password"], code, code.replace("-", ""), key):
        assert secret.encode() not in content
    with sqlite3.connect(tmp_path / "test.db") as database:
        (password_hash,) = database.execute("SELECT password_hash FROM users").fetchone()
    assert password_hash.startswith("$argon2id$")


def test_nothing_private_is_in_the_log(server, caplog):
    with caplog.at_level(logging.DEBUG):
        code = sign_up(server).json()["recovery_code"]
        sign_up(server)
        log_in(server, password="something-else")
        new_code = recover(server, code).json()["recovery_code"]
    log = caplog.text
    assert "Created account 1" in log
    private = (PERSON["password"], PERSON["email"], PERSON["name"], NEW_PASSWORD, code, new_code)
    for text in (*private, "something-else", server.cookies[COOKIE]):
        assert text not in log


def test_the_same_password_is_scrambled_differently_each_time():
    first, second = scramble_password("green-Lamp-42"), scramble_password("green-Lamp-42")
    assert first != second
    assert is_password("green-Lamp-42", first)
    assert not is_password("green-lamp-42", first)
    assert not is_password("a" * 100_000, first)


def test_the_cookie_is_protected(server):
    cookie = sign_up(server).headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "secure" not in cookie  # this computer uses http
    safe = TestClient(server.app, base_url="https://testserver")
    assert "secure" in log_in(safe).headers["set-cookie"].lower()


def test_guessing_a_password_is_stopped(server):
    sign_up(server)
    attacker = other_browser(server)
    for _ in range(MOST_WRONG_TRIES):
        assert log_in(attacker, password="wrong-guess").status_code == 401
    blocked = log_in(attacker)  # now even the right password is refused
    assert blocked.status_code == 429
    assert "Wait 15 minutes" in blocked.json()["detail"]
    assert int(blocked.headers["retry-after"]) <= WAIT_MINUTES * 60
    assert log_in(attacker, email="other@example.com").status_code == 401  # others can go on


def test_guessing_the_recovery_code_is_stopped(server):
    sign_up(server)
    for _ in range(MOST_WRONG_TRIES):
        assert recover(server, make_recovery_code()).status_code == 401
    assert recover(server, make_recovery_code()).status_code == 429


def test_correct_logins_are_never_blocked(server):
    sign_up(server)
    for _ in range(MOST_WRONG_TRIES + 2):
        assert log_in(server).status_code == 200


def test_tries_are_forgotten_after_the_waiting_time():
    time = [0.0]
    tries = TryLimit(clock=lambda: time[0])
    for _ in range(3):
        tries.start("a", most=3)
    with pytest.raises(HTTPException):
        tries.start("a", most=3)
    tries.start("b", most=3)
    time[0] = WAIT_MINUTES * 60 + 1
    tries.start("a", most=3)
    assert set(tries.tries) == {"a"}  # the old ones do not fill the memory


def test_the_recovery_code_gives_a_new_password(server):
    code = sign_up(server).json()["recovery_code"]
    new_browser = other_browser(server)
    reply = recover(new_browser, code.lower().replace("-", " "))
    assert reply.status_code == 200
    assert new_browser.get("/api/account").status_code == 200
    assert server.get("/api/account").status_code == 401  # other browsers are logged out
    assert log_in(server).status_code == 401
    assert log_in(server, password=NEW_PASSWORD).status_code == 200
    # The old code works only once, and the new one works now
    assert recover(server, code).json()["detail"] == WRONG_CODE
    assert recover(server, reply.json()["recovery_code"], password="third-Door-9").is_success


def test_the_recovery_code_of_somebody_else_does_not_work(server):
    sign_up(server)
    code = sign_up(other_browser(server), email="ravi@example.com").json()["recovery_code"]
    assert recover(server, code).status_code == 401
    assert recover(server, code, email="nobody@example.com").json()["detail"] == WRONG_CODE


def test_look_alike_letters_in_a_recovery_code_are_fine():
    code = "01234-56789-ABCDE-FGH10"
    assert is_recovery_code("ol234 56789 abcde fghio", scramble_recovery_code(code))
    assert len({make_recovery_code() for _ in range(100)}) == 100


def test_change_the_name(server):
    assert server.patch("/api/account", json={"name": "Asha"}).status_code == 401
    sign_up(server)
    assert server.patch("/api/account", json={"name": "  Asha   K "}).json()["name"] == "Asha K"
    assert server.get("/api/account").json()["name"] == "Asha K"
    assert server.patch("/api/account", json={"name": " "}).status_code == 422


def test_change_the_password(server):
    sign_up(server)
    phone = other_browser(server)
    log_in(phone)
    form = {"old_password": "wrong-one", "new_password": NEW_PASSWORD}
    assert server.put("/api/account/password", json=form).status_code == 403
    assert phone.get("/api/account").status_code == 200
    form["old_password"] = PERSON["password"]
    assert server.put("/api/account/password", json=form).status_code == 204
    assert server.get("/api/account").status_code == 200  # this browser stays logged in
    assert phone.get("/api/account").status_code == 401
    assert log_in(phone).status_code == 401
    assert log_in(phone, password=NEW_PASSWORD).status_code == 200


def test_an_old_login_ends(server):
    sign_up(server)
    with server.app.state.database() as database:
        database.execute(update(Login).values(ends_at=now() - timedelta(seconds=1)))
        database.commit()
    assert server.get("/api/account").status_code == 401
    log_in(server)
    with server.app.state.database() as database:
        assert len(database.scalars(select(Login)).all()) == 1  # the old one is removed


@pytest.mark.parametrize("key", [None, "invented-key"])
def test_photos_are_only_checked_after_logging_in(server, key):
    if key:
        server.cookies.set(COOKIE, key)
    reply = server.post("/api/checks", files={"photo": ("photo.jpg", b"x")})
    assert (reply.status_code, reply.json()["detail"]) == (401, LOG_IN_FIRST)
    assert server.get("/api/checks").status_code == 401


@pytest.mark.parametrize("source", ["cross-site", "same-site"])
def test_other_websites_cannot_act_for_a_user(server, source):
    sign_up(server)
    headers = {"sec-fetch-site": source}
    assert server.post("/api/logout", headers=headers).status_code == 403
    assert server.get("/api/account").status_code == 200
    headers = {"sec-fetch-site": "same-origin"}
    assert server.post("/api/logout", headers=headers).status_code == 204


def test_a_text_that_looks_like_a_database_command_is_only_text(server):
    sign_up(server, name="'); DROP TABLE users; --")
    assert server.get("/api/account").json()["name"] == "'); DROP TABLE users; --"
    assert log_in(server, password="' OR '1'='1").status_code == 401


def test_accounts_stay_after_the_server_starts_again(start_server):
    sign_up(start_server())
    assert log_in(start_server()).status_code == 200


def test_a_new_recovery_code_replaces_the_old_one(server):
    old = sign_up(server).json()["recovery_code"]
    address = "/api/account/recovery-code"
    assert other_browser(server).post(address, json={"password": "x"}).status_code == 401
    assert server.post(address, json={"password": "wrong-one"}).status_code == 403
    new = server.post(address, json={"password": PERSON["password"]}).json()["recovery_code"]
    assert recover(other_browser(server), old).status_code == 401
    assert recover(other_browser(server), new).status_code == 200


def test_guessing_the_password_inside_an_account_is_stopped(server):
    sign_up(server)
    for _ in range(MOST_WRONG_TRIES):
        server.post("/api/account/recovery-code", json={"password": "wrong-one"})
    right = {"password": PERSON["password"]}
    assert server.post("/api/account/recovery-code", json=right).status_code == 429
    assert server.post("/api/account/delete", json=right).status_code == 429
