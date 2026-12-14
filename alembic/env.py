"""Use the same PostgreSQL URL and SQLModel metadata as KickVault."""
from logging.config import fileConfig

from alembic import context
from reflex.model import get_engine
from sqlmodel import SQLModel

from inventory_app import models  # noqa: F401 - registers table metadata

if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

engine = get_engine()
if context.is_offline_mode():
    context.configure(url=engine.url, target_metadata=SQLModel.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=SQLModel.metadata)
        with context.begin_transaction():
            context.run_migrations()
