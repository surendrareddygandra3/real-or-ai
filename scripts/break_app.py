"""Use the app in all the wrong ways that a real user or an attacker might, on a real server.

Run: python -m scripts.break_app
It starts its own server with an empty database, which is removed afterwards.
"""

import argparse
import json
import secrets
import socket
import sys
import tempfile
import time
import zipfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from io import BytesIO
from pathlib import Path

import httpx
import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from scripts.check_light_models import SETS
from scripts.check_many_users import answers_of, run_server
from scripts.report_final_tests import read_rows
from src.common.config import RESULTS_DIR
from src.common.logger import get_logger, setup_logging

logger = get_logger("scripts.break_app")

BROKEN_LETTER = "\ud800"  # half of an emoji. JSON can carry it, but no file or database can
PASSWORD = secrets.token_hex()


class Results:
    """Counts what went well, and remembers what did not."""

    def __init__(self) -> None:
        self.passed: dict[str, int] = {}
        self.failed: list[str] = []

    def add(self, group: str, name: str, is_fine: bool, seen: object = "") -> None:
        """Note one try."""
        self.passed[group] = self.passed.get(group, 0) + is_fine
        if not is_fine:
            self.failed.append(f"{group} | {name} | {seen}")
            logger.error("[8.1] %s | %s | %s", group, name, seen)

    def expect(self, group: str, name: str, reply: httpx.Response, *wanted: int) -> None:
        """Note one answer of the server. A refusal must have a text for the user."""
        is_fine = reply.status_code in wanted
        if reply.status_code >= 400 and is_fine:
            is_fine = bool(reply.json().get("detail"))
        self.add(group, name, is_fine, f"{reply.status_code} {reply.text[:120]}")


def make_image(width: int = 600, height: int = 500, mode: str = "RGB") -> Image.Image:
    """Return a picture with soft colours and some noise."""
    noise = np.random.default_rng(1).integers(0, 60, (50, 60, 3), dtype=np.uint8)
    return Image.fromarray(noise + 90).resize((width, height)).convert(mode)


def save(image: Image.Image, kind: str = "JPEG", **options) -> bytes:
    """Return the picture as a file."""
    file = BytesIO()
    image.save(file, kind, **options)
    return file.getvalue()


def make_word_file() -> bytes:
    """Return a small file that is built like a Word document."""
    file = BytesIO()
    with zipfile.ZipFile(file, "w") as word:
        word.writestr("word/document.xml", "<w:document/>")
    return file.getvalue()


def make_bomb() -> bytes:
    """Return a tiny PNG that says it has 2,500 million pixels."""
    content = bytearray(save(Image.new("L", (300, 300)), "PNG"))
    content[16:24] = (50_000).to_bytes(4, "big") * 2
    return bytes(content)


def wrong_files() -> dict[str, bytes]:
    """Return files that the app must refuse."""
    photo, frames = save(make_image()), [make_image(300, 300), make_image(300, 300, "L")]
    moving = {"save_all": True, "append_images": frames[1:], "duration": 100}
    return {
        "empty file": b"",
        "one letter": b"x",
        "Word file": make_word_file(),
        "PDF": b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF",
        "program": b"MZ" + secrets.token_bytes(5000),
        "video": b"\x00\x00\x00\x18ftypmp42" + secrets.token_bytes(5000),
        "web page": b"<html><script>alert(1)</script></html>",
        "SVG with a script": b"<svg xmlns='http://www.w3.org/2000/svg'><script/></svg>",
        "random bytes": secrets.token_bytes(100_000),
        "only the start of a JPG": photo[:200],
        "half of a JPG": photo[: len(photo) // 2],
        "half of a PNG": save(make_image(), "PNG")[:20_000],
        "TIFF": save(make_image(), "TIFF"),
        "moving GIF": save(frames[0], "GIF", **moving),
        "moving WebP": save(frames[0], "WEBP", **moving),
        "moving PNG": save(frames[0], "PNG", **moving),
        "too small by one pixel": save(make_image(255, 600)),
        "one pixel": save(make_image(1, 1)),
        "65 million pixels": save(Image.new("L", (10_000, 6_500))),
        "tiny file that opens very big": make_bomb(),
        "26 MB": photo + bytes(26 * 1024 * 1024 - len(photo)),
        "40 MB": bytes(40 * 1024 * 1024),
    }


def strange_photos() -> dict[str, bytes]:
    """Return unusual photos that the app must still be able to check."""
    turned, text = Image.Exif(), PngInfo()
    turned[0x0112] = 6
    text.add_text("Comment", "x" * 900_000)
    deep = Image.fromarray(np.linspace(0, 65535, 300 * 300, dtype=np.uint16).reshape(300, 300))
    return {
        "smallest allowed": save(make_image(256, 256)),
        "very long": save(make_image(256, 20_000)),
        "very wide": save(make_image(20_000, 256)),
        "all black": save(Image.new("RGB", (800, 800))),
        "all white": save(Image.new("RGB", (800, 800), "white")),
        "black and white": save(make_image(mode="L")),
        "print colours (CMYK)": save(make_image(mode="CMYK")),
        "see-through PNG": save(Image.new("RGBA", (500, 500), (255, 0, 0, 0)), "PNG"),
        "PNG with few colours": save(make_image(mode="P"), "PNG"),
        "PNG with 16 bits": save(deep, "PNG"),
        "turned by the camera": save(make_image(), exif=turned),
        "wrong camera details": save(make_image(), exif=b"Exif\x00\x00" + secrets.token_bytes(200)),
        "a very long hidden text": save(make_image(), "PNG", pnginfo=text),
        "extra data at the end": save(make_image()) + secrets.token_bytes(1_000_000),
        "saved in steps": save(make_image(), progressive=True),
        "still GIF": save(make_image(), "GIF"),
        "BMP": save(make_image(), "BMP"),
        "WebP": save(make_image(), "WEBP"),
        "AVIF": save(make_image(), "AVIF"),
        "60 million pixels": save(make_image(10_000, 6_000), quality=60),
    }


STRANGE_NAMES = {
    "emoji": "🏖️ holiday 😀.jpg",
    "Telugu": "నా ఫోటో.jpg",
    "as long as a computer allows": "a" * 251 + ".jpg",
    "a path": "../../../backend/main.py",
    "a Windows path": "C:\\Windows\\system32\\cmd.exe",
    "a script": "<img src=x onerror=alert(1)>.jpg",
    "a database command": "'; DROP TABLE checks; --.jpg",
    "written backwards": "photo\u202egpj.exe",
    "only spaces": "   ",
    "a Word name": "letter.docx",
}

PDF_NAMES = ("emoji", "Telugu", "a script", "written backwards")  # a PDF takes some seconds


def send(user: httpx.Client, content: bytes, name: str = "photo.jpg") -> httpx.Response:
    """Send one photo."""
    return user.post("/api/checks", files={"photo": (name, content)})


def sign_up(address: str) -> httpx.Client:
    """Create a new account, and return its browser."""
    user = httpx.Client(base_url=address, timeout=120)
    email = f"{secrets.token_hex(6)}@example.com"
    form = {"name": "Test", "email": email, "password": PASSWORD}
    user.post("/api/accounts", json=form).raise_for_status()
    return user


def try_files(user: httpx.Client, results: Results) -> None:
    """Send wrong files, strange photos and strange names."""
    for name, content in wrong_files().items():
        results.expect("Wrong files are refused", name, send(user, content), 413, 422)
    for name, content in strange_photos().items():
        results.expect("Unusual photos are checked", name, send(user, content), 200)
    photo = save(make_image())
    for name, file_name in STRANGE_NAMES.items():
        reply = send(user, photo, file_name)
        results.expect("Strange file names", name, reply, 200)
        if reply.status_code == 200:
            shown = reply.json()["file_name"]
            is_safe = 0 < len(shown) <= 120 and not set("/\\\u202e") & set(shown)
            results.add("Strange file names", f"{name}: safe to show", is_safe, shown)
        if name in PDF_NAMES:
            report = user.get(f"/api/checks/{reply.json()['id']}/report")
            results.expect("Strange file names", f"{name}: PDF", report, 200)


def try_requests(user: httpx.Client, address: str, results: Results) -> None:
    """Send requests that the website would never send."""
    group, photo = "Wrong requests are refused", save(make_image())
    check = send(user, photo).json()["id"]
    form = {"Content-Type": "multipart/form-data; boundary=x"}
    tries = {
        "no photo": user.post("/api/checks"),
        "text in place of a photo": user.post("/api/checks", data={"photo": "hello"}),
        "wrong field": user.post("/api/checks", files={"file": ("a.jpg", photo)}),
        "broken form": user.post("/api/checks", content=b"--x\r\nbroken", headers=form),
        "unknown check": user.get("/api/checks/nothing"),
        "very long check number": user.get("/api/checks/" + "a" * 5000),
        "impossibly long file name": send(user, photo, "a" * 5000 + ".jpg"),
        "unknown model": user.get(f"/api/checks/{check}/areas/other"),
        "wrong feedback": user.put(f"/api/checks/{check}/feedback", json={"feedback": "maybe"}),
        "page 0": user.get("/api/checks?page=0"),
        "huge page number": user.get("/api/checks?page=" + "9" * 40),
        "page as a word": user.get("/api/checks?page=two"),
        "very long search": user.get("/api/checks", params={"search": "a" * 5000}),
        "wrong filter": user.get("/api/checks?answer=maybe"),
        "wrong way to ask": user.put("/api/checks"),
        "unknown function": user.get("/api/admin"),
        "broken JSON": user.post("/api/login", content=b"{", headers={"Content-Type": "text/json"}),
        "list as JSON": user.post("/api/login", json=[1, 2]),
        "very deep JSON": user.post("/api/login", content=b"[" * 60_000),
        "another website": user.delete("/api/checks", headers={"Sec-Fetch-Site": "cross-site"}),
    }
    for name, reply in tries.items():
        results.expect(group, name, reply, 400, 403, 404, 405, 413, 422)
    for search in (
        "%",
        "_",
        "'",
        '"',
        "\\",
        "\x00",
        "%00",
        BROKEN_LETTER.encode("utf-8", "replace"),
    ):
        reply = user.get("/api/checks", params={"search": search})
        results.expect("Strange searches", repr(search), reply, 200)
    secret_files = ["/../backend/main.py", "/..%2f..%2fREADME.md", "/%2e%2e/%2e%2e/storage/app.db"]
    secret_files += ["/api/checks/..%2f..%2fcheck.db/photo"]
    secret_files += ["/assets/..%5c..%5c..%5cREADME.md", "/C:/Windows/win.ini", "/.env"]
    for path in secret_files:
        reply = user.get(path)
        is_page = reply.status_code == 200 and "<!doctype html>" in reply.text.lower()[:50]
        is_fine = reply.status_code == 404 or is_page
        results.add("Our own files stay secret", path, is_fine, reply.status_code)
    with closing(sign_up(address)) as other:
        for name, reply in {
            "open": other.get(f"/api/checks/{check}"),
            "photo": other.get(f"/api/checks/{check}/photo"),
            "PDF": other.get(f"/api/checks/{check}/report"),
            "parts": other.get(f"/api/checks/{check}/areas/cnn"),
            "feedback": other.put(f"/api/checks/{check}/feedback", json={"feedback": "right"}),
            "delete": other.delete(f"/api/checks/{check}"),
        }.items():
            results.expect("Photos of other users stay secret", name, reply, 404)
    with httpx.Client(base_url=address, cookies={"login": "x" * 3000}) as stranger:
        for path in ("", f"/{check}", f"/{check}/photo", f"/{check}/report"):
            reply = stranger.get(f"/api/checks{path}")
            results.expect("Photos of other users stay secret", f"no login {path[-7:]}", reply, 401)


def try_logins(address: str, results: Results) -> None:
    """Fill in the account forms in wrong ways, and guess a password."""
    group = "Wrong logins and forms"
    with httpx.Client(base_url=address, timeout=60) as user:

        def post(path: str, **form) -> httpx.Response:
            # json.dumps writes the broken letter as text, as a browser does
            headers = {"Content-Type": "application/json"}
            return user.post(path, content=json.dumps(form), headers=headers)

        good = {"name": "Test", "email": "guess@example.com", "password": PASSWORD}
        for name, changes in {
            "broken letter in the name": {"name": f"Ravi {BROKEN_LETTER}"},
            "broken letter in the email": {"email": f"a{BROKEN_LETTER}@example.com"},
            "broken letter in the password": {"password": f"long password {BROKEN_LETTER}"},
            "number as a name": {"name": 5},
            "nothing as a password": {"password": None},
            "only spaces as a name": {"name": "   "},
            "very long name": {"name": "a" * 5000},
            "very long email": {"email": "a" * 5000 + "@example.com"},
            "very long password": {"password": "a" * 50_000},
            "short password": {"password": "abc"},
            "two emails": {"email": "a@example.com,b@example.com"},
        }.items():
            results.expect(group, f"sign up: {name}", post("/api/accounts", **good | changes), 422)
        results.expect(group, "correct sign up", post("/api/accounts", **good), 201)
        results.expect(group, "same email again", post("/api/accounts", **good), 409)
        code = {"email": good["email"], "new_password": secrets.token_hex()}
        for name, reply in {
            "broken letter as a password": post(
                "/api/login", email="b@example.com", password=BROKEN_LETTER
            ),
            "database command": post("/api/login", email="b@example.com", password="' OR 1=1 --"),
            "unknown email": post("/api/login", email="nobody@example.com", password=PASSWORD),
            "broken recovery code": post("/api/recover", recovery_code=BROKEN_LETTER, **code),
            "empty recovery code": post("/api/recover", recovery_code="", **code),
        }.items():
            results.expect(group, name, reply, 401, 422)
        email = good["email"].upper()  # capital letters must not give more tries
        last = [post("/api/login", email=email, password=f"wrong {n}") for n in range(8)][-1]
        results.expect(group, "guessing is stopped", last, 429)
        locked = post("/api/login", email=good["email"], password=PASSWORD)
        results.expect(group, "also the correct password waits", locked, 429)


def cut_uploads(address: str, user: httpx.Client, results: Results) -> None:
    """Start uploads and go away in the middle, like a phone that loses its connection."""
    host, port = address.removeprefix("http://").split(":")
    cookie = "; ".join(f"{name}={value}" for name, value in user.cookies.items())
    head = (
        f"POST /api/checks HTTP/1.1\r\nHost: {host}\r\nCookie: {cookie}\r\n"
        "Content-Type: multipart/form-data; boundary=x\r\nContent-Length: 5000000\r\n\r\n"
        '--x\r\nContent-Disposition: form-data; name="photo"; filename="a.jpg"\r\n\r\n'
    )
    before = user.get("/api/checks").json()["total"]
    for _ in range(20):
        with socket.create_connection((host, int(port))) as line:
            line.sendall(head.encode() + bytes(300_000))
    time.sleep(1)
    after = user.get("/api/checks")
    results.expect("Lost connections", "the server still works", after, 200)
    same = after.json()["total"] == before
    results.add("Lost connections", "nothing half is saved", same, after.json()["total"])


def at_the_same_time(jobs: list[Callable[[], httpx.Response]]) -> list[int]:
    """Do things at the same moment. Returns the status of each."""
    with ThreadPoolExecutor(len(jobs)) as pool:
        return [job.result().status_code for job in [pool.submit(job) for job in jobs]]


def try_collisions(address: str, results: Results) -> None:
    """Do things at the same moment that do not fit together."""
    group, photo = "Things at the same moment", save(make_image(3000, 2000))

    def note(name: str, statuses: list[int], allowed: set[int]) -> None:
        results.add(group, name, set(statuses) <= allowed, statuses)

    for round_number in range(5):
        user = sign_up(address)

        def leave(user: httpx.Client = user, wait: float = 0.08 * round_number) -> httpx.Response:
            time.sleep(wait)
            return user.post("/api/account/delete", json={"password": PASSWORD})

        sends = [lambda user=user: send(user, photo) for _ in range(3)]
        rename = [lambda user=user: user.patch("/api/account", json={"name": "New"})] * 2
        note(
            "delete the account during checks",
            at_the_same_time([*sends, *rename, leave]),
            {200, 204, 401},
        )
        user.close()
    with closing(sign_up(address)) as user:
        for _ in range(3):
            one = f"/api/checks/{send(user, photo).json()['id']}"
            jobs = [
                lambda one=one: user.get(f"{one}/areas/cnn"),
                lambda one=one: user.put(f"{one}/feedback", json={"feedback": "right"}),
                lambda one=one: user.put(f"{one}/feedback", json={"feedback": "wrong"}),
                lambda one=one: user.get(f"{one}/report"),
                lambda one=one: user.get(f"{one}/photo"),
                lambda one=one: user.delete(one),
                lambda one=one: user.delete(one),
            ]
            note("delete a check while it is used", at_the_same_time(jobs), {200, 204, 404})
        send(user, photo)
        clear = [lambda: user.delete("/api/checks")] * 3
        note("delete the history three times", at_the_same_time(clear), {204})
    form = {"name": "Test", "email": "twice@example.com", "password": PASSWORD}
    twice = [lambda: httpx.post(f"{address}/api/accounts", json=form, timeout=60)] * 4
    statuses = at_the_same_time(twice)
    results.add(
        group, "one email signs up four times", sorted(statuses) == [201, 409, 409, 409], statuses
    )


def check_many_photos(user: httpx.Client, count: int, results: Results) -> None:
    """Send many photos in a row. The answers and the speed must stay the same."""
    folder, file_name = SETS["real-life"]
    names = [row["file_name"] for row in read_rows(RESULTS_DIR / file_name)][:count]
    group, times, first = f"{count} photos in a row", [], None
    before = user.get("/api/checks").json()["total"]
    for name in names:
        content = (folder / name).read_bytes()
        start = time.perf_counter()
        reply = send(user, content, Path(name).name)
        times.append(time.perf_counter() - start)
        results.expect(group, name, reply, 200)
        first = first or (content, answers_of(reply.json()))
    history = user.get("/api/checks").json()
    results.add(
        group, "all are in the history", history["total"] == before + count, history["total"]
    )
    same = answers_of(send(user, first[0]).json()) == first[1]
    results.add(group, "the first photo gets the same answer again", same)
    start, end = np.median(times[:10]), np.median(times[-10:])
    logger.info("[8.1] Time for one photo: %.2f s at the start, %.2f s at the end", start, end)


def main() -> int:
    """Return 1 if something went wrong."""
    parser = argparse.ArgumentParser(description="Try to break the app")
    parser.add_argument("--photos", type=int, default=50, help="how many photos in a row")
    options = parser.parse_args()
    setup_logging("break_app")
    results = Results()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
        with run_server(Path(empty)) as address, closing(sign_up(address)) as user:
            try_files(user, results)
            try_requests(user, address, results)
            cut_uploads(address, user, results)
            try_collisions(address, results)
            check_many_photos(user, options.photos, results)
            checks = user.get("/api/checks").json()["total"]
            files = len(list((Path(empty) / "photos").iterdir()))
            results.add(
                "Nothing is left over", "two files for each check", files == 2 * checks, files
            )
            leave = user.post("/api/account/delete", json={"password": PASSWORD})
            results.expect("Nothing is left over", "delete the account", leave, 204)
            left = len(list((Path(empty) / "photos").iterdir()))
            results.add("Nothing is left over", "no photo stays", left == 0, left)
            try_logins(address, results)  # last, because it uses up the tries of this address
    for group, count in results.passed.items():
        logger.info("[8.1] %s: %d fine", group, count)
    total = sum(results.passed.values())
    logger.info("RESULT: %d fine, %d wrong", total, len(results.failed))
    return 1 if results.failed else 0


if __name__ == "__main__":
    sys.exit(main())
