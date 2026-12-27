"""Find and download phone photos from the Wikimedia Commons website."""

import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from src.common.logger import get_logger

logger = get_logger("src.data.commons")

ADDRESS = "https://commons.wikimedia.org/w/api.php?"
HEADERS = {"User-Agent": "photo-dataset-study/1.0"}
PAUSE = 5  # seconds between questions, because the website asks programs to go slowly
TRIES = 8
WIDTH = 1920  # pixels. The website asks programs not to take the originals

PHONES = re.compile(
    r"iphone|galaxy|xiaomi|redmi|poco|pixel|vivo|oppo|oneplus|realme|motorola|moto g|huawei"
    r"|honor|nothing|infinix|tecno|samsung sm|xperia",
    re.IGNORECASE,
)
NOT_PHONES = re.compile(r"tab |tab$|ipad|watch|camera|nx\d", re.IGNORECASE)
EDITORS = re.compile(
    r"photoshop|lightroom|gimp|snapseed|picasa|darktable|pixelmator|photoscape|canva|picsart"
    r"|meitu|affinity|capture one|luminar|rawtherapee|photopea|paint|topaz|remini|facetune"
    r"|hugin|acdsee|irfan|faststone|editor|photodirector|vsco|polarr|dxo",
    re.IGNORECASE,
)
NOT_PHOTOS = re.compile(r"screenshot|scan|\bmap\b|logo|diagram|document|poster", re.IGNORECASE)
FREE = re.compile(r"^(cc0|cc by|public domain)", re.IGNORECASE)
FIRST_YEAR = 2020


def ask(question: dict) -> dict:
    """Send one question. When the website is busy, wait as long as it asks and try again."""
    address = ADDRESS + urllib.parse.urlencode({"format": "json", "formatversion": 2, **question})
    for attempt in range(1, TRIES + 1):
        time.sleep(PAUSE)
        try:
            request = urllib.request.Request(address, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=60) as answer:
                content = json.load(answer)
            if "error" not in content:
                return content
            if attempt == TRIES:
                raise RuntimeError(content["error"].get("info"))
            wait = 30  # the search is often busy for a moment
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or attempt == TRIES:
                raise
            wait = int(error.headers.get("Retry-After") or 30) + 1
        except (TimeoutError, urllib.error.URLError):
            if attempt == TRIES:
                raise
            wait = 30
        logger.info("The website asks us to wait %d seconds", wait)
        time.sleep(wait)
    raise RuntimeError("No answer")


def download(link: str, path: Path) -> None:
    """Save one photo. When the website is busy, wait as long as it asks and try again."""
    for attempt in range(1, TRIES + 1):
        try:
            request = urllib.request.Request(link, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=60) as answer:
                content = answer.read()
            # A new name first, so that a stopped download never leaves half a photo
            unfinished = path.with_suffix(".part")
            unfinished.write_bytes(content)
            unfinished.replace(path)
            return
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or attempt == TRIES:
                raise
            wait = int(error.headers.get("Retry-After") or 10) + 1
            logger.info("The website asks us to wait %d seconds", wait)
            time.sleep(wait)


def list_phones(smallest: int) -> dict[str, int]:
    """Return the names of the photo groups of phones, with their number of photos."""
    found: dict[str, int] = {}
    more: dict = {}
    while True:
        answer = ask(
            {"action": "query", "list": "allcategories", "acprefix": "Taken with "}
            | {"aclimit": 500, "acprop": "size", "acmin": smallest}
            | more
        )
        for group in answer["query"]["allcategories"]:
            name = group["category"]
            if PHONES.search(name) and not NOT_PHONES.search(name):
                found[name] = group["files"]
        if "continue" not in answer:
            return found
        more = answer["continue"]


def read_photo(page: dict) -> dict[str, str] | None:
    """Return the details of one photo, or None when we cannot use it."""
    info = (page.get("imageinfo") or [{}])[0]
    more = {name: str(value["value"]) for name, value in info.get("extmetadata", {}).items()}
    camera = {item["name"]: str(item["value"]) for item in info.get("commonmetadata") or []}
    year = re.search(r"(20\d\d)[-:]", camera.get("DateTimeOriginal", ""))
    size = sorted((info.get("width", 0), info.get("height", 0)))
    good = (
        info.get("mime") == "image/jpeg"
        and size[0] >= 1000
        and size[1] <= 2.2 * size[0]
        and year is not None
        and int(year[1]) >= FIRST_YEAR
        and camera.get("Model")
        and not EDITORS.search(camera.get("Software", ""))
        and not NOT_PHOTOS.search(page["title"])
        and FREE.search(more.get("LicenseShortName", ""))
        and info.get("user")
    )
    if not good:
        return None
    artist = html.unescape(re.sub(r"<[^>]+>", "", more.get("Artist", ""))).strip()
    return {
        "page": info["descriptionurl"],
        "file_link": info.get("thumburl") or info["url"],
        "photographer": " ".join((artist or info["user"]).split())[:80],
        "account": info["user"],
        "licence": more["LicenseShortName"],
        "phone": f"{camera.get('Make', '')} {camera['Model']}".strip(),
        "year": year[1],
    }


def read_group(name: str, start: str) -> list[dict[str, str]]:
    """Return up to 50 usable photos of one phone, added to the website after this moment."""
    answer = ask(
        {"action": "query", "generator": "categorymembers", "gcmtitle": f"Category:{name}"}
        | {"gcmtype": "file", "gcmlimit": 50, "gcmsort": "timestamp", "gcmstart": start}
        | {"prop": "imageinfo", "iiprop": "url|user|mime|size|extmetadata|commonmetadata"}
        | {"iiurlwidth": WIDTH, "iiextmetadatafilter": "LicenseShortName|Artist"}
    )
    photos = (read_photo(page) for page in answer.get("query", {}).get("pages", []))
    return [photo for photo in photos if photo]


def search_photos(word: str, brand: str, start: int) -> list[dict[str, str]] | None:
    """Return usable photos of one phone brand whose page has this word. None: no more pages."""
    answer = ask(
        {"action": "query", "generator": "search", "gsrnamespace": 6, "gsrlimit": 50}
        | {"gsrsearch": f'{word} "Taken with" {brand} filemime:image/jpeg', "gsroffset": start}
        | {"prop": "imageinfo|categories", "cllimit": 500}
        | {"iiprop": "url|user|mime|size|extmetadata|commonmetadata"}
        | {"iiurlwidth": WIDTH, "iiextmetadatafilter": "LicenseShortName|Artist"}
    )
    pages = answer.get("query", {}).get("pages", [])
    if not pages:
        return None
    photos = (read_photo(page) for page in pages if is_from_phone(page))
    return [photo for photo in photos if photo]


def is_from_phone(page: dict) -> bool:
    """Tell if one of the groups of a photo is a phone."""
    groups = [group["title"].removeprefix("Category:") for group in page.get("categories", [])]
    return any(
        name.startswith("Taken with ") and PHONES.search(name) and not NOT_PHONES.search(name)
        for name in groups
    )
