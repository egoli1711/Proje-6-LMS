"""SQLAlchemy database engine, session factory, and lifecycle helpers."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.core.config import get_settings

PROJECT_ROOT = Path(__file__).resolve().parent


def normalize_database_url(database_url: str) -> str:
    """Anchor relative sqlite:///./... URLs to the project root directory."""
    if database_url.startswith("sqlite:///./"):
        rel = database_url[len("sqlite:///./") :]
        abs_path = (PROJECT_ROOT / rel).resolve()
        return f"sqlite:///{abs_path.as_posix()}"
    return database_url


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def _configure_sqlite_connection(dbapi_connection: Any, _connection_record: Any) -> None:
    """Enable foreign keys, WAL mode, and memory/cache tuning for SQLite."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA cache_size=-16000")
    cursor.execute("PRAGMA temp_store=MEMORY")
    cursor.close()


def create_db_engine(database_url: str | None = None, **kwargs: Any) -> Engine:
    """Create a SQLAlchemy engine compatible with SQLite and PostgreSQL."""
    url = normalize_database_url(database_url or get_settings().database_url)
    connect_args: dict[str, Any] = kwargs.pop("connect_args", {})
    if url.startswith("sqlite"):
        connect_args.setdefault("check_same_thread", False)

    db_engine = create_engine(url, connect_args=connect_args, pool_pre_ping=True, **kwargs)

    if url.startswith("sqlite"):
        event.listen(db_engine, "connect", _configure_sqlite_connection)

    return db_engine


engine: Engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine: Engine | None = None) -> None:
    """Create all registered ORM tables if they do not exist."""
    import models  # noqa: F401  -- ensures ORM models are registered on Base.metadata

    Base.metadata.create_all(bind=target_engine or engine)


def check_db_connection(db: Session | None = None) -> bool:
    """Verify database connectivity via a lightweight SELECT 1 query."""
    owns_session = db is None
    session = db if db is not None else SessionLocal()
    try:
        result = session.execute(text("SELECT 1")).scalar()
        return result == 1
    except Exception:
        return False
    finally:
        if owns_session:
            session.close()
