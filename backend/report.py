"""Download the PDF report of a saved check."""

from datetime import timedelta, timezone
from io import BytesIO
from pathlib import PurePath
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Query, Request, Response
from PIL import Image
from sqlalchemy.orm.exc import ObjectDeletedError

from backend.database import Database
from backend.history import NO_CHECK, OwnCheck, read_check
from backend.important_areas import get_areas
from backend.report_page import ModelPart, ReportContent, make_report
from src.common.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/checks", tags=["History"])

MOST_MINUTES = 14 * 60  # no place on Earth is further from UTC


def make_download_header(file_name: str) -> str:
    """Return the header that tells the browser to save the file, and under which name."""
    name = f"Report - {PurePath(file_name).stem}.pdf"
    # The second form is for names with letters of other languages
    return f"attachment; filename=\"report.pdf\"; filename*=UTF-8''{quote(name, safe='')}"


@router.get(
    "/{check_id}/report",
    summary="Download the PDF report",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def read_report(
    check: OwnCheck,
    database: Database,
    request: Request,
    utc_minutes: Annotated[
        int,
        Query(
            ge=-MOST_MINUTES,
            le=MOST_MINUTES,
            description="Time zone of the user, in minutes from UTC. India is 330",
        ),
    ] = 0,
) -> Response:
    """Return one A4 page with the answer, both models and their important parts."""
    saved = read_check(check)
    try:
        photo = Image.open(BytesIO(request.app.state.photos.photo_file(check.id).read_bytes()))
        areas = {a.model: get_areas(check, a.model, database, request.app) for a in saved.answers}
    except (FileNotFoundError, ObjectDeletedError) as error:  # deleted in the meantime
        raise HTTPException(404, NO_CHECK) from error
    zone = timezone(timedelta(minutes=utc_minutes))
    content = ReportContent(
        file_name=saved.file_name,
        checked_at=saved.checked_at.astimezone(zone),
        photo=photo,
        models=[
            ModelPart(
                name=answer.name,
                answer=answer.answer,
                confidence=answer.confidence,
                best_in_our_tests=answer.best_in_our_tests,
                grid=areas[answer.model].grid if areas[answer.model].clear else None,
                confidence_covered=areas[answer.model].confidence_covered,
            )
            for answer in saved.answers
        ],
        **saved.main.model_dump(),
    )
    report = make_report(content)
    logger.info("Made a report of %d KB", len(report) // 1024)
    headers = {
        "Content-Disposition": make_download_header(saved.file_name),
        "Cache-Control": "no-store",
    }
    return Response(report, media_type="application/pdf", headers=headers)
