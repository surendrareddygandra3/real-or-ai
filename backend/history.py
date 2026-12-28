"""The saved checks of a user: search, open and delete. Nobody else can see them."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select

from backend.accounts import (
    COOKIE,
    WRONG_PASSWORD,
    CurrentLogin,
    ProofForm,
    prove_password,
)
from backend.database import Check, Database, User
from backend.photo_check import MainResult, ModelAnswer, PhotoCheck
from src.common.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/checks", tags=["History"])
account_router = APIRouter(prefix="/api/account", tags=["Account"])

PAGE_SIZE = 20

NO_CHECK = "This check does not exist, or it was deleted."
NOT_DELETED = "The photo could not be deleted. Try again in a moment."


class HistoryRow(BaseModel):
    """One line of the history."""

    id: str
    file_name: str
    checked_at: datetime
    answer: Literal["ai", "real", "not_sure"]
    confidence: float | None


class Feedback(BaseModel):
    """What the user says about the main answer."""

    feedback: Literal["right", "wrong"]


class History(BaseModel):
    """One page of the history, with the newest checks first."""

    checks: list[HistoryRow]
    total: int = Field(description="How many checks fit the search, on all pages together")
    page: int
    page_size: int


def find_check(check_id: str, login: CurrentLogin, database: Database) -> Check:
    """Return a check of this user. A check of another user looks as if it does not exist."""
    own = (Check.id == check_id) & (Check.user_id == login.user_id)
    check = database.scalar(select(Check).where(own))
    if check is None:
        raise HTTPException(404, NO_CHECK)
    return check


OwnCheck = Annotated[Check, Depends(find_check)]


def delete_checks(ids: list[str], database: Database, request: Request) -> None:
    """Delete checks with their photos. It is fine if another request deletes them too.

    The photo goes first, so none can stay by mistake.
    """
    try:
        for check_id in ids:
            request.app.state.photos.delete(check_id)
            database.execute(delete(Check).where(Check.id == check_id))
            database.commit()
    except OSError as error:
        logger.warning("A photo could not be deleted: %s", type(error).__name__)
        raise HTTPException(503, NOT_DELETED) from error


@router.get("", summary="Search the history")
def read_history(
    login: CurrentLogin,
    database: Database,
    search: Annotated[str, Query(max_length=120, description="Part of the file name")] = "",
    answer: Literal["ai", "real", "not_sure"] | None = None,
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
) -> History:
    """Return the checks of this user, with the newest first."""
    wanted = [Check.user_id == login.user_id]
    if search.strip():
        # autoescape: "%" and "_" in the search are normal letters
        wanted.append(Check.file_name.icontains(search.strip(), autoescape=True))
    if answer:
        wanted.append(Check.answer == answer)
    total = database.scalar(select(func.count()).select_from(Check).where(*wanted))
    newest = select(Check).where(*wanted).order_by(Check.created_at.desc(), Check.id)
    checks = database.scalars(newest.limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE))
    rows = [
        HistoryRow(
            id=check.id,
            file_name=check.file_name,
            checked_at=check.created_at.replace(tzinfo=UTC),
            answer=check.answer,
            confidence=check.confidence,
        )
        for check in checks
    ]
    return History(checks=rows, total=total, page=page, page_size=PAGE_SIZE)


@router.get("/{check_id}", summary="Open a saved check")
def read_check(check: OwnCheck) -> PhotoCheck:
    """Return the same result as on the day of the check."""
    return PhotoCheck(
        id=check.id,
        file_name=check.file_name,
        checked_at=check.created_at.replace(tzinfo=UTC),
        main=MainResult(
            answer=check.answer, confidence=check.confidence, reason=check.reason, tip=check.tip
        ),
        answers=[ModelAnswer(**answer) for answer in check.answers],
        feedback=check.feedback,
    )


@router.get("/{check_id}/photo", summary="The photo of a saved check", response_class=Response)
def read_photo_file(check: OwnCheck, request: Request) -> Response:
    """Return the small copy of the photo."""
    try:
        content = request.app.state.photos.photo_file(check.id).read_bytes()
    except FileNotFoundError as error:
        raise HTTPException(404, NO_CHECK) from error
    # no-store: the browser must not keep it, so it cannot be seen after logging out
    return Response(content, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.put("/{check_id}/feedback", status_code=204, summary="Say if the answer was right")
def save_feedback(form: Feedback, check: OwnCheck, database: Database) -> None:
    """Save what the user says about the answer. The answer itself stays the same."""
    check.feedback = form.feedback
    database.commit()
    logger.info("A user says that the answer %s was %s", check.answer, form.feedback)


@router.delete("/{check_id}", status_code=204, summary="Delete a check and its photo")
def delete_check(check: OwnCheck, database: Database, request: Request) -> None:
    """Delete one check for ever."""
    delete_checks([check.id], database, request)
    logger.info("Deleted 1 check")


@router.delete("", status_code=204, summary="Delete the whole history")
def delete_history(login: CurrentLogin, database: Database, request: Request) -> None:
    """Delete all checks of this user, with their photos."""
    ids = list(database.scalars(select(Check.id).where(Check.user_id == login.user_id)))
    delete_checks(ids, database, request)
    logger.info("Deleted %d checks", len(ids))


@account_router.post("/delete", status_code=204, summary="Delete the account and everything in it")
def delete_account(
    form: ProofForm, login: CurrentLogin, database: Database, request: Request, response: Response
) -> None:
    """Delete the user, all logins, all checks and all photos for ever."""
    user = login.user
    prove_password(form.password, user, request, WRONG_PASSWORD)
    number = user.id
    ids = list(database.scalars(select(Check.id).where(Check.user_id == number)))
    delete_checks(ids, database, request)
    database.execute(delete(User).where(User.id == number))  # the logins go with it
    database.commit()
    response.delete_cookie(COOKIE, httponly=True, samesite="strict")
    logger.info("Deleted account %d with %d checks", number, len(ids))
