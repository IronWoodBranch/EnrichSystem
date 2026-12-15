from alembic import context
from lifeagent.config import get_settings
from lifeagent.db import create_database_engine, metadata

with create_database_engine(get_settings()).connect() as connection:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
