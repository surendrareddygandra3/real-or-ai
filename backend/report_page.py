"""Draw the PDF report of one check: a single A4 page."""

import logging
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from pathlib import Path

from fpdf import FPDF
from PIL import Image

from src.common.logger import get_logger
from src.light.areas import draw_areas

logger = get_logger(__name__)
logging.getLogger("fontTools").setLevel(logging.ERROR)  # it reports every unused table

# All sizes are in millimetres. An A4 page is 210 x 297
EDGE, GAP = 18, 10
HALF = (210 - 2 * EDGE - GAP) / 2  # width of the left and of the right side
RIGHT = EDGE + HALF + GAP
PHOTO_TOP, PHOTO_HEIGHT = 40, 84
TABLE_TOP = 136
PARTS_TOP, PARTS_HEIGHT = 179, 62
NOTE_TOP = 265

TEAL, DARK, GREY, LIGHT = (15, 118, 110), (28, 39, 38), (82, 97, 95), (222, 229, 228)
ANSWERS = {
    "ai": ("AI-generated", (180, 83, 9)),
    "real": ("Real photo", (21, 128, 61)),
    "not_sure": ("Not sure", GREY),
}
NOTE = (
    "This tool can be wrong, so don't use this report as the only proof. The coloured parts "
    "affected the answer of a model most. They do not prove that these parts are fake. The models "
    "look only at the square in the middle of the photo."
)

# The first font that this computer has is used
FONTS = {
    "": ["C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    "B": ["C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}
# More fonts for file names in other languages. They are big, so they are loaded only if needed
OTHER_FONTS = [
    ("Indian", 0x0900, 0x0DFF, ["C:/Windows/Fonts/Nirmala.ttc", "C:/Windows/Fonts/Nirmala.ttf"]),
    ("Korean", 0xAC00, 0xD7AF, ["C:/Windows/Fonts/malgun.ttf"]),
    ("Chinese", 0x2E80, 0x9FFF, ["C:/Windows/Fonts/msyh.ttc"]),
    ("Symbols", 0x2190, 0x2BFF, ["C:/Windows/Fonts/seguisym.ttf"]),
    ("Symbols", 0x1F000, 0x1FAFF, ["C:/Windows/Fonts/seguisym.ttf"]),
]
LONGEST_NAME = 60
MONTHS = (
    "January February March April May June July August September October November December".split()
)


@dataclass(frozen=True)
class ModelPart:
    """What the report shows about one model."""

    name: str
    answer: str  # "ai" or "real"
    confidence: float
    best_in_our_tests: bool
    grid: list[list[float]] | None  # the important parts. None if no single part mattered
    confidence_covered: float


@dataclass(frozen=True)
class ReportContent:
    """Everything that is on the page."""

    file_name: str
    checked_at: datetime  # in the time zone of the user
    answer: str  # "ai", "real" or "not_sure"
    confidence: float | None
    reason: str
    tip: str | None
    models: list[ModelPart]
    photo: Image.Image


def percent(share: float) -> str:
    """Return whole percent. Rounded down like on the website, so 99.9% never becomes 100%."""
    return f"{int(share * 100)}%"


def write_time(time: datetime) -> str:
    """Return a time such as "28 December 2026, 12:06 AM"."""
    hour = time.hour % 12 or 12
    half = "AM" if time.hour < 12 else "PM"
    return f"{time.day} {MONTHS[time.month - 1]} {time.year}, {hour}:{time.minute:02d} {half}"


def shorten(name: str, most: int = LONGEST_NAME) -> str:
    """Leave out the middle of a long file name, so that its end (".jpg") stays visible."""
    if len(name) <= most:
        return name
    return f"{name[: most - 16]}…{name[-15:]}"


def find_font(files: list[str]) -> str | None:
    """Return the first font file that exists."""
    return next((file for file in files if Path(file).exists()), None)


class ReportPage(FPDF):
    """An A4 page with the fonts and small helpers of the report."""

    def __init__(self, text: str) -> None:
        super().__init__(format="A4")
        self.set_auto_page_break(False)  # the report always has one page
        self.set_margins(EDGE, EDGE)
        self.c_margin = 0  # texts start exactly at the edge
        self.set_title("Real or AI: report")
        self.set_lang("en")
        self.family = self.load_fonts(text)
        self.add_page()

    def load_fonts(self, text: str) -> str:
        """Load the fonts that the text needs. Returns the name of the main one."""
        files = {style: find_font(names) for style, names in FONTS.items()}
        if not all(files.values()):
            logger.warning("The fonts of the report are missing, so special letters are lost")
            return "helvetica"
        for style, file in files.items():
            self.add_font("Main", style, file)
        more = []
        for family, first, last, names in OTHER_FONTS:
            needed = any(first <= ord(letter) <= last for letter in text)
            if needed and family not in more and (file := find_font(names)):
                self.add_font(family, "", file)
                more.append(family)
        if more:
            self.set_fallback_fonts(more, exact_match=False)
            self.set_text_shaping(True)  # joins the letters of Indian languages correctly
        return "Main"

    def write_text(
        self, text: str, x: float, y: float, width: float, *, size: float = 10, **look
    ) -> float:
        """Write a text that can have several lines. Returns where it ends."""
        self.set_font(self.family, "B" if look.get("bold") else "", size)
        self.set_text_color(*look.get("colour", DARK))
        if self.family == "helvetica":  # this old font knows only Western letters
            text = text.replace("…", "...").encode("latin-1", "replace").decode("latin-1")
        self.set_xy(x, y)
        align = look.get("align", "L")
        self.multi_cell(width, size * 0.5, text, align=align)
        return self.get_y()

    def place_photo(self, photo: Image.Image, x: float, y: float, box: tuple, text: str) -> float:
        """Draw a photo as big as possible inside a box. Returns where it ends."""
        scale = min(box[0] / photo.width, box[1] / photo.height)
        width, height = photo.width * scale, photo.height * scale
        file = BytesIO()
        photo.save(file, "JPEG", quality=85)
        self.image(file, x, y, width, height, alt_text=text)
        return y + height

    def line_across(self, y: float) -> None:
        """Draw a thin line over the whole width."""
        self.set_draw_color(*LIGHT)
        self.set_line_width(0.3)
        self.line(EDGE, y, 210 - EDGE, y)


def draw_top(page: ReportPage, content: ReportContent) -> None:
    """Write the name of the app, and the photo with the main answer next to it."""
    page.write_text("Real or AI", EDGE, 16, HALF, size=18, bold=True, colour=TEAL)
    page.write_text("Report of a photo check", RIGHT, 18, HALF, size=11, colour=GREY, align="R")
    page.line_across(31)

    page.place_photo(content.photo, EDGE, PHOTO_TOP, (HALF, PHOTO_HEIGHT), "The checked photo")
    words, colour = ANSWERS[content.answer]
    y = page.write_text(words, RIGHT, PHOTO_TOP, HALF, size=26, bold=True, colour=colour) + 1
    if content.confidence is not None:
        y = page.write_text(f"{percent(content.confidence)} sure", RIGHT, y, HALF, size=14) + 1
    y = page.write_text(content.reason, RIGHT, y + 3, HALF, size=11) + 2
    if content.tip:
        y = page.write_text(content.tip, RIGHT, y, HALF, colour=GREY) + 2
    y = page.write_text("File", RIGHT, y + 5, HALF, size=9, colour=GREY)
    y = page.write_text(shorten(content.file_name), RIGHT, y, HALF) + 3
    y = page.write_text("Checked", RIGHT, y, HALF, size=9, colour=GREY)
    page.write_text(write_time(content.checked_at), RIGHT, y, HALF)


def draw_models(page: ReportPage, models: list[ModelPart]) -> None:
    """Write the answer of each model, with a bar that shows how sure it was."""
    page.write_text("Answers of both models", EDGE, TABLE_TOP, HALF, size=13, bold=True)
    y = TABLE_TOP + 10
    for model in models:
        page.line_across(y)
        name = model.name + (" (best in our tests)" if model.best_in_our_tests else "")
        words, colour = ANSWERS[model.answer]
        page.write_text(name, EDGE, y + 3, 58, size=11)
        page.write_text(words, EDGE + 60, y + 3, 32, size=11, bold=True, colour=colour)
        bar = 210 - EDGE - 16 - RIGHT
        page.set_fill_color(*LIGHT)
        page.rect(RIGHT, y + 4.2, bar, 3, "F")
        page.set_fill_color(*colour)
        page.rect(RIGHT, y + 4.2, bar * model.confidence, 3, "F")
        page.write_text(percent(model.confidence), 210 - EDGE - 14, y + 3, 14, size=11, align="R")
        y += 11
    page.line_across(y)


def draw_parts(page: ReportPage, content: ReportContent) -> None:
    """Draw the photo once for each model, with colour on its important parts."""
    page.write_text("Important parts", EDGE, PARTS_TOP, HALF, size=13, bold=True)
    for x, model in zip((EDGE, RIGHT), content.models, strict=True):
        if model.grid:
            photo = draw_areas(content.photo, model.grid)
            text = (
                f"{model.name}: with the strongest part covered, it is "
                f"{percent(model.confidence_covered)} sure of this answer, "
                f"not {percent(model.confidence)}."
            )
        else:
            photo = content.photo
            text = f"{model.name}: no single part made a real difference."
        box = (HALF, PARTS_HEIGHT)
        end = page.place_photo(photo, x, PARTS_TOP + 9, box, f"Important parts for {model.name}")
        page.write_text(text, x, end + 2, HALF, size=9, colour=GREY)


def make_report(content: ReportContent) -> bytes:
    """Return the finished PDF file."""
    page = ReportPage(content.file_name)
    draw_top(page, content)
    draw_models(page, content.models)
    draw_parts(page, content)
    page.line_across(NOTE_TOP)
    page.write_text(NOTE, EDGE, NOTE_TOP + 4, 210 - 2 * EDGE, size=9, colour=GREY)
    return bytes(page.output())
