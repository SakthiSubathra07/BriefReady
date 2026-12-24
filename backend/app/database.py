import os
from functools import lru_cache
from pathlib import Path

from sqlalchemy import (
    Boolean,
    MetaData,
    Table,
    Text,
    create_engine,
    event,
)
from sqlalchemy import Column as C
from sqlalchemy import ForeignKey as FK
from sqlalchemy import Integer as I
from sqlalchemy import String as S

from .config import settings

meta = MetaData()


def key():
    return C("id", S(80), primary_key=True)


def owner():
    return C(
        "owner",
        S(80),
        FK("accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


def expires():
    return C("expires", I, nullable=False, index=True)


accounts = Table(
    "accounts",
    meta,
    key(),
    C("email", S(320), unique=True, nullable=False),
    C("name", S(100)),
    C("password", Text),
    C("workspace", S(100)),
    C("days", I),
    C("briefs", Boolean),
    C("designs", Boolean),
)
sessions = Table("sessions", meta, key(), owner(), expires())
codes = Table(
    "challenges",
    meta,
    key(),
    C("purpose", S(100)),
    C("digest", S(80)),
    C("attempts", I),
    expires(),
)
projects = Table(
    "projects",
    meta,
    key(),
    owner(),
    C("title", S(120)),
    C("client", S(100)),
    C("email", S(320)),
    C("industry", S(60)),
    C("request", Text),
    C("snapshot", Text),
    C("version", I),
    C("updated", I),
)


def project():
    return C(
        "project",
        S(80),
        FK("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


links = Table(
    "invitations",
    meta,
    key(),
    project(),
    C("token", S(80), unique=True),
    C("grant_hash", S(80)),
    C("until", I),
    C("state", S(24)),
    C("form", Text),
    expires(),
)
messages = Table(
    "conversations",
    meta,
    key(),
    project(),
    C("created", I),
    C("body", Text),
    C("temporary", Boolean),
    expires(),
)
preferences = Table(
    "design_preferences", meta, key(), project(), C("body", Text), expires()
)

local = Path(
    os.getenv("BRIEFREADY_LOCAL", str(Path(__file__).resolve().parents[1] / ".local"))
)
production = settings.app_env == "production"


@lru_cache
def engine():
    url = os.getenv("DATABASE_URL", "")
    if url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+psycopg://" + url.split("://", 1)[1]
    if production and not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("Private workspaces require PostgreSQL")
    if not url:
        local.mkdir(parents=True, exist_ok=True, mode=0o700)
        url = "sqlite:///" + str(local / "workspace.sqlite")
    db = create_engine(url, pool_pre_ping=True, hide_parameters=True)
    if db.dialect.name == "sqlite":

        @event.listens_for(db, "connect")
        def configure(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")

        meta.create_all(db)
    return db
