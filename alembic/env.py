import asyncio
from logging.config import fileConfig
import sys
import os

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context

#add base path in sys.path(list[path])
sys.path.insert(0, os.path.realpath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.settings import settings
from app.models import BaseModel

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# % alembic considers as variable expansion, cause escape throw %
db_url = settings.DATABASE_URL_asyncpg.replace('%','%%')

# set real url instead of mock
config.set_main_option("sqlalchemy.url", db_url)

# check way to alembic.ini exists
if config.config_file_name is not None:
    # initial alembic logs throw rules in alembic.ini
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' migration
target_metadata = BaseModel.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    # extract connection to db string
    url = config.get_main_option("sqlalchemy.url")
    # setting context
    context.configure(
        url=url,
        target_metadata=target_metadata,
        # set value of param directly
        literal_binds=True,
        # set format named param
        dialect_opts={"paramstyle": "named"},
    )

    # open transaction in alembic context
    with context.begin_transaction():
        #Generate and print migration SQL
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        # Run upgrade() or downgrade() from migration scripts
        context.run_migrations()


async def run_async_migrations() -> None:
    """In this scenario we need to create an Engine
    and associate a connection with the context.

    """

    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        # turn off connection pool
        poolclass=pool.NullPool,
    )

    # Open an async database connection
    async with connectable.connect() as connection:

        await connection.run_sync(do_run_migrations)
    # Dispose of the engine resources before exiting
    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    # Create an event loop and run the async migrations to completion
    asyncio.run(run_async_migrations())

# check online/offline flag
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
