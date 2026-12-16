from alembic import context
from lifeagent.config import get_settings
from lifeagent.db import create_database_engine, metadata

engine = context.config.attributes.get("engine") or create_database_engine(get_settings())
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
