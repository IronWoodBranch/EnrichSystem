from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from lifeagent.config import Settings
from lifeagent.db import create_database_engine


@pytest.fixture
def engine():
    # A unique schema with no public fallback, even when a migration fails.
    admin = create_database_engine(Settings())
    schema = "test_" + uuid4().hex
    with admin.begin() as conn:
        conn.execute(CreateSchema(schema))
    db = create_engine(
        admin.url,
        connect_args={"options": f"-csearch_path={schema}"},
        hide_parameters=True,
    )
    try:
        config = Config("alembic.ini")
        config.attributes["engine"] = db
        command.upgrade(config, "head")
        yield db
    finally:
        db.dispose()
        with admin.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True))
        admin.dispose()
