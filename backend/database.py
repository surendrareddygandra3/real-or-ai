"""The database of the app: one small file on this computer. It is never on GitHub."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import JSON, Engine, ForeignKey, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from sqlalchemy.orm import sessionmaker as make_sessions


def now() -> datetime:
    """Return the time now. All times in the database are in UTC."""
    return datetime.now(UTC)


class Base(DeclarativeBase):
    """The start of every table."""


class User(Base):
    """A person with an account."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    # Only scrambled forms. The real password and recovery code are never stored
    password_hash: Mapped[str]
    recovery_hash: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=now)


class Login(Base):
    """One browser in which a user is logged in."""

    __tablename__ = "logins"

    key_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    ends_at: Mapped[datetime] = mapped_column(index=True)
    user: Mapped[User] = relationship(lazy="joined", innerjoin=True)


class Check(Base):
    """One checked photo in the history of a user."""

    __tablename__ = "checks"

    id: Mapped[str] = mapped_column(primary_key=True)  # random, so nobody can guess it
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(default=now)
    file_name: Mapped[str]
    width: Mapped[int]  # of the original photo
    height: Mapped[int]
    answer: Mapped[str]  # the main answer: ai, real or not_sure
    confidence: Mapped[float | None]
    reason: Mapped[str]
    tip: Mapped[str | None]
    answers: Mapped[list] = mapped_column(JSON)  # of each model
    areas: Mapped[dict] = mapped_column(JSON, default=dict)  # the important parts, by model
    feedback: Mapped[str | None]  # what the user says about the answer: right or wrong


def add_new_columns(engine: Engine) -> None:
    """Add columns that a database file from an older version does not have yet."""
    known = {column["name"] for column in inspect(engine).get_columns("checks")}
    if "feedback" not in known:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE checks ADD COLUMN feedback VARCHAR"))


def open_database(file: Path) -> make_sessions[Session]:
    """Open the database file, and make it if it does not exist."""
    file.parent.mkdir(parents=True, exist_ok=True)
    # hide_parameters keeps emails out of error messages, so also out of the log
    engine = create_engine(f"sqlite:///{file}", hide_parameters=True)

    @event.listens_for(engine, "connect")
    def check_links(connection, _record) -> None:
        # SQLite checks the links between tables only if we ask for it
        connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    add_new_columns(engine)
    return make_sessions(engine)


def get_database(request: Request) -> Iterator[Session]:
    """Give a function of the server its own connection, and close it afterwards."""
    with request.app.state.database() as database:
        yield database


Database = Annotated[Session, Depends(get_database)]
