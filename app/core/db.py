from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession
)

from app.core.settings import settings


# for async functions
async_engine = create_async_engine(
    settings.DATABASE_URL_asyncpg,
    # print qsl requests
    echo=True,
    # check connection before requests SELECT 1
    pool_pre_ping=True,
    # set numbers of connections
    pool_size=settings.POOL_SIZE,
    # add connections, when everyone are busy
    max_overflow=settings.MAX_OVERFLOW
)

async_session = async_sessionmaker(
# set engine for requests
    bind=async_engine,
# turn off auto-clean object after commit
# (remaind object in memory, don't need to new select when you work with obj)
    expire_on_commit=False
<<<<<<< Updated upstream
    # autoflush=False # turn off auto-set object to db before select
=======

>>>>>>> Stashed changes
)


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session

