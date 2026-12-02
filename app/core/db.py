from typing import AsyncGenerator, Generator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.settings import settings
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

# for async functions
async_engine = create_async_engine(
    settings.DATABASE_URL_asyncpg,
    # print qsl requests
    echo=True,
    # check connection before requests
    pool_pre_ping=True,
    #set numbers of connections
    pool_size=settings.POOL_SIZE,
    #add connections, when everyone are busy
    max_overflow=settings.MAX_OVERFLOW
)

async_session = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False, #turn off auto-clean object after commit (remaind object in memory, don't need to new select when you work with object )
    #autoflush=False # turn off auto-set object to db before select
)

async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


# for sync functions
sync_engine = create_engine(
settings.DATABASE_URL_psycopg,
    # print qsl requests
    echo=True,
    # check connection before requests
    pool_pre_ping=True,
    #set numbers of connections
    pool_size=settings.POOL_SIZE,
    #add connections, when everyone are busy
    max_overflow=settings.MAX_OVERFLOW
)
sync_session = sessionmaker(bind=sync_engine)

# Generator[YieldType, SendType, ReturnType]
def get_sync_db()->Generator[Session, None, None]:
    with sync_session() as session:
        yield session
