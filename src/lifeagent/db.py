"""Connection factory only; no schema creation or connection at import time."""

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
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
