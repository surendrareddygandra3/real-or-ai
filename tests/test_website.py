"""Tests for the website that the server sends: one address for the whole app."""

import pytest

from backend.website import NO_FUNCTION

PAGE = "<!doctype html><title>Real or AI</title>"


@pytest.fixture
def folder(tmp_path):
    folder = tmp_path / "website"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text(PAGE)
    (folder / "theme.js").write_text("1")
    (folder / "assets" / "index-abc.js").write_text("let x = 1;" * 500)
    (tmp_path / "secret.txt").write_text("private")
    return folder


@pytest.fixture
def server(folder, start_server):
    return start_server()


@pytest.mark.parametrize("address", ["/", "/index.html", "/check", "/check/abc123", "/wrong/link"])
def test_each_screen_gets_the_page(server, address):
    reply = server.get(address)
    assert (reply.status_code, reply.text) == (200, PAGE)
    assert reply.headers["cache-control"] == "no-cache"  # so a new version is seen at once
    assert "default-src 'self'" in reply.headers["content-security-policy"]


def test_files_have_the_right_type_and_are_kept_by_the_browser(server):
    script = server.get("/assets/index-abc.js")
    assert script.headers["content-type"].startswith("text/javascript")
    assert "immutable" in script.headers["cache-control"]
    assert script.headers["content-encoding"] == "gzip"
    assert server.get("/theme.js").headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("address", ["/assets/old-file.js", "/missing.png"])
def test_a_missing_file_is_not_the_page(server, address):
    assert server.get(address).status_code == 404


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_a_wrong_function_is_not_the_page(server, method):
    reply = server.request(method, "/api/wrong")
    assert (reply.status_code, reply.json()) in [
        (404, {"detail": NO_FUNCTION}),
        (405, {"detail": "Method Not Allowed"}),
    ]


@pytest.mark.parametrize("address", ["/../secret.txt", "/%2e%2e/secret.txt", "/..%5csecret.txt"])
def test_files_outside_the_website_stay_private(server, address):
    assert "private" not in server.get(address).text


def test_all_answers_tell_the_browser_to_be_strict(server):
    for address in ("/", "/api/health", "/api/account", "/assets/index-abc.js"):
        headers = server.get(address).headers
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["x-frame-options"] == "DENY"


def test_without_the_website_the_server_still_works(start_server):
    server = start_server()
    assert server.get("/").status_code == 503
    assert "npm --prefix frontend run build" in server.get("/").text
    assert server.get("/api/health").json() == {"status": "ok"}
