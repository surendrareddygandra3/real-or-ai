"""Create an account, log in and out, use the recovery code, change the name or password."""

from datetime import timedelta
from typing import Annotated

from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AfterValidator, BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import Database, Login, User, now
from backend.safety import TryLimit
from backend.secret_values import (
    NO_ACCOUNT_HASH,
    find_password_problem,
    is_password,
    is_recovery_code,
    make_login_key,
    make_recovery_code,
    scramble_key,
    scramble_password,
    scramble_recovery_code,
)
from src.common.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["Account"])

COOKIE = "login"
LOGIN_DAYS = 30
LONGEST_NAME = 60
MOST_WRONG_TRIES = 5  # for one email, from one address
MOST_FROM_ONE_ADDRESS = 30  # for all emails together, because people can share an address

LOG_IN_FIRST = "Log in first."
WRONG_LOGIN = "The email or password is not correct."
WRONG_CODE = "The email or recovery code is not correct."
WRONG_OLD_PASSWORD = "The old password is not correct."
WRONG_PASSWORD = "The password is not correct."
WRONG_EMAIL = "This is not a complete email address. Check it, for example name@example.com."
EMAIL_USED = "This email already has an account. Log in, or use your recovery code."
NO_NAME = "Enter your name."
LONG_NAME = f"This name is too long. Use at most {LONGEST_NAME} characters."


def refuse_broken_letters(text: str) -> str:
    """Refuse half letters, such as half of an emoji. Nothing can save or scramble them."""
    if any("\ud800" <= letter <= "\udfff" for letter in text):
        raise ValueError("broken letter")
    return text


Text = Annotated[str, AfterValidator(refuse_broken_letters)]


class NewAccount(BaseModel):
    """What a person fills in to create an account."""

    name: Text
    email: Text
    password: Text


class LoginForm(BaseModel):
    """What a person fills in to log in."""

    email: Text
    password: Text


class RecoveryForm(BaseModel):
    """What a person fills in after forgetting the password."""

    email: Text
    recovery_code: Text
    new_password: Text


class NameForm(BaseModel):
    """A new name."""

    name: Text


class PasswordForm(BaseModel):
    """A new password, with the old one as proof."""

    old_password: Text
    new_password: Text


class ProofForm(BaseModel):
    """The password, as proof that it is really the user."""

    password: Text


class Account(BaseModel):
    """What the website may know about the user who is logged in."""

    name: str
    email: str


class AccountWithCode(Account):
    """The account, with a recovery code that is shown only this one time."""

    recovery_code: str = Field(examples=["7KQ2M-XV90B-3TRHD-W5JZ8"])


def get_login(request: Request, database: Database) -> Login:
    """Return the login of this browser. Raises HTTPException if there is none."""
    key = request.cookies.get(COOKIE)
    login = None
    if key:
        find = select(Login).where(Login.key_hash == scramble_key(key), Login.ends_at > now())
        login = database.scalar(find)
    if login is None:
        raise HTTPException(401, LOG_IN_FIRST)
    return login


CurrentLogin = Annotated[Login, Depends(get_login)]


def start_login(user: User, database: Session, request: Request, response: Response) -> None:
    """Log the user in. The browser gets a random key, and the database only its scrambled form."""
    key = make_login_key()
    ends_at = now() + timedelta(days=LOGIN_DAYS)
    database.execute(delete(Login).where(Login.ends_at <= now()))
    if old := request.cookies.get(COOKIE):
        database.execute(delete(Login).where(Login.key_hash == scramble_key(old)))
    database.add(Login(key_hash=scramble_key(key), user_id=user.id, ends_at=ends_at))
    database.commit()
    response.set_cookie(
        COOKIE,
        key,
        max_age=LOGIN_DAYS * 24 * 60 * 60,
        httponly=True,  # scripts in the page cannot read it
        samesite="strict",  # other websites cannot use it
        secure=request.url.scheme == "https",
    )


def clean_name(name: str) -> str:
    """Return the name without extra spaces. Raises HTTPException if it cannot be used."""
    name = " ".join(name.split())
    if not name:
        raise HTTPException(422, NO_NAME)
    if len(name) > LONGEST_NAME:
        raise HTTPException(422, LONG_NAME)
    return name


def clean_email(email: str) -> str:
    """Return the email in one fixed form, so that nobody gets two accounts by accident."""
    try:
        return validate_email(email.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError as error:
        raise HTTPException(422, WRONG_EMAIL) from error


def check_new_password(password: str, email: str) -> None:
    """Raise HTTPException if a new password is not good enough."""
    if problem := find_password_problem(password, email):
        raise HTTPException(422, problem)


def count_try(request: Request, email: str) -> tuple[TryLimit, str, str]:
    """Count one try to get into an account. Raises HTTPException after too many."""
    address = request.client.host if request.client else "unknown"
    tries, one, all_emails = request.app.state.tries, f"{address} {email}", address
    tries.start(all_emails, MOST_FROM_ONE_ADDRESS)
    tries.start(one, MOST_WRONG_TRIES)
    return tries, one, all_emails


def forget_try(tries: TryLimit, one: str, all_emails: str) -> None:
    """Do not count a try that was correct."""
    tries.forget(one)
    tries.forget_one(all_emails)


def prove_password(password: str, user: User, request: Request, message: str) -> None:
    """Raise HTTPException if this is not the password of the user."""
    counted = count_try(request, user.email)
    if not is_password(password, user.password_hash):
        raise HTTPException(403, message)
    forget_try(*counted)


@router.post("/accounts", status_code=201, summary="Create an account and log in")
def create_account(
    form: NewAccount, database: Database, request: Request, response: Response
) -> AccountWithCode:
    """Create an account. The recovery code is in the answer, and is never shown again."""
    name, email = clean_name(form.name), clean_email(form.email)
    check_new_password(form.password, email)
    address = request.client.host if request.client else "unknown"
    request.app.state.tries.start(f"new {address}", MOST_FROM_ONE_ADDRESS)
    code = make_recovery_code()
    user = User(
        name=name,
        email=email,
        password_hash=scramble_password(form.password),
        recovery_hash=scramble_recovery_code(code),
    )
    database.add(user)
    try:
        database.flush()
    except IntegrityError as error:
        raise HTTPException(409, EMAIL_USED) from error
    start_login(user, database, request, response)
    logger.info("Created account %d", user.id)
    return AccountWithCode(name=user.name, email=user.email, recovery_code=code)


@router.post("/login", summary="Log in")
def log_in(form: LoginForm, database: Database, request: Request, response: Response) -> Account:
    """Log in. The message is the same for a wrong email and a wrong password."""
    email = clean_email(form.email)
    counted = count_try(request, email)
    user = database.scalar(select(User).where(User.email == email))
    correct = is_password(form.password, user.password_hash if user else NO_ACCOUNT_HASH)
    if user is None or not correct:
        logger.info("A login did not work")
        raise HTTPException(401, WRONG_LOGIN)
    forget_try(*counted)
    start_login(user, database, request, response)
    logger.info("Account %d logged in", user.id)
    return Account(name=user.name, email=user.email)


@router.post("/logout", status_code=204, summary="Log out")
def log_out(database: Database, request: Request, response: Response) -> None:
    """Log out in this browser. It also works if the login has ended already."""
    if key := request.cookies.get(COOKIE):
        database.execute(delete(Login).where(Login.key_hash == scramble_key(key)))
        database.commit()
    response.delete_cookie(COOKIE, httponly=True, samesite="strict")


@router.post("/recover", summary="Set a new password with the recovery code")
def recover(
    form: RecoveryForm, database: Database, request: Request, response: Response
) -> AccountWithCode:
    """Set a new password and log in. The old code stops working, and a new one is given."""
    email = clean_email(form.email)
    check_new_password(form.new_password, email)
    counted = count_try(request, email)
    user = database.scalar(select(User).where(User.email == email))
    if user is None or not is_recovery_code(form.recovery_code, user.recovery_hash):
        logger.info("A recovery did not work")
        raise HTTPException(401, WRONG_CODE)
    forget_try(*counted)
    code = make_recovery_code()
    user.password_hash = scramble_password(form.new_password)
    user.recovery_hash = scramble_recovery_code(code)
    database.execute(delete(Login).where(Login.user_id == user.id))
    start_login(user, database, request, response)
    logger.info("Account %d got a new password with the recovery code", user.id)
    return AccountWithCode(name=user.name, email=user.email, recovery_code=code)


@router.get("/account", summary="Who is logged in?")
def read_account(login: CurrentLogin) -> Account:
    """Return the name and email of the user who is logged in."""
    return Account(name=login.user.name, email=login.user.email)


@router.patch("/account", summary="Change the name")
def change_name(form: NameForm, login: CurrentLogin, database: Database) -> Account:
    """Change the name of the user who is logged in."""
    login.user.name = clean_name(form.name)
    database.commit()
    return Account(name=login.user.name, email=login.user.email)


@router.put("/account/password", status_code=204, summary="Change the password")
def change_password(
    form: PasswordForm, login: CurrentLogin, database: Database, request: Request
) -> None:
    """Change the password. All other browsers of this user are logged out."""
    user = login.user
    check_new_password(form.new_password, user.email)
    prove_password(form.old_password, user, request, WRONG_OLD_PASSWORD)
    user.password_hash = scramble_password(form.new_password)
    others = (Login.user_id == user.id) & (Login.key_hash != login.key_hash)
    database.execute(delete(Login).where(others))
    database.commit()
    logger.info("Account %d changed the password", user.id)


@router.post("/account/recovery-code", summary="Get a new recovery code")
def renew_recovery_code(
    form: ProofForm, login: CurrentLogin, database: Database, request: Request
) -> AccountWithCode:
    """Give a new recovery code, for a user who has lost the old one. The old one stops working."""
    user = login.user
    prove_password(form.password, user, request, WRONG_PASSWORD)
    code = make_recovery_code()
    user.recovery_hash = scramble_recovery_code(code)
    database.commit()
    logger.info("Account %d got a new recovery code", user.id)
    return AccountWithCode(name=user.name, email=user.email, recovery_code=code)
