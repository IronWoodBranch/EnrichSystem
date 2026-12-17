"""Connection factory only; no schema creation or connection at import time."""

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
)
from sqlalchemy.engine import Engine, make_url

from lifeagent.config import Settings


def create_database_engine(settings: Settings) -> Engine:
    if settings.database_url is None:
        raise RuntimeError("Configure LIFEAGENT_DATABASE_URL before using persistence")
    url = make_url(settings.database_url.get_secret_value())
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        raise ValueError("LIFEAGENT_DATABASE_URL must point to PostgreSQL")
    url = url.set(drivername="postgresql+psycopg")
    if not url.password and settings.postgres_password:
        url = url.set(password=settings.postgres_password.get_secret_value())
    return create_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
    )


metadata = MetaData()
entries = Table(
    "entries",
    metadata,
    Column("id", String, primary_key=True),
    Column("day", Date, nullable=False, index=True),
    Column("created", String, nullable=False),
    Column("text", Text, nullable=False),
    Column("items", JSON, nullable=False),
    Column("confirmed", Boolean, nullable=False),
    Column("version", Integer, nullable=False),
    Column("trace", JSON, nullable=False),
)
goals = Table(
    "goals",
    metadata,
    Column("category", String, primary_key=True),
    Column("target", Integer, nullable=False),
)
reports = Table(
    "reports",
    metadata,
    Column("id", String, primary_key=True),
    Column("facts", JSON),
    Column("trace", JSON),
)

books = Table(
    "books",
    metadata,
    Column("id", String, primary_key=True),
    Column("title", Text, nullable=False),
    Column("total_pages", Integer),
    Column("current_page", Integer, nullable=False),
    Column("completed", Boolean, nullable=False),
    Column("manually_completed", Boolean, nullable=False),
    Column("notes", Text, nullable=False),
    Column("started_on", Date, nullable=False),
    Column("finished_on", Date),
    Column("deleted_at", DateTime(timezone=True)),
    CheckConstraint("total_pages > 0 AND current_page BETWEEN 0 AND total_pages"),
    CheckConstraint("current_page >= 0", name="books_page_nonnegative"),
    CheckConstraint(
        "completed = (finished_on IS NOT NULL) AND (completed OR NOT manually_completed)"
    ),
)

sessions = Table(
    "reading_sessions",
    metadata,
    Column("book_id", ForeignKey("books.id"), primary_key=True),
    Column("day", Date, primary_key=True),
    Column("current_page", Integer, nullable=False),
    Column("minutes", Integer),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    CheckConstraint("minutes BETWEEN 0 AND 1440 AND current_page >= 0"),
)

history = Table(
    "reading_history",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("book_id", ForeignKey("books.id"), nullable=False, index=True),
    Column("day", Date, nullable=False),
    Column("before", JSON, nullable=False),
    Column("after", JSON, nullable=False),
    Column("source", String, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    CheckConstraint("source IN ('manual', 'entry_confirm')"),
)
