from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import asyncpg

import settings


_postgres_pool: asyncpg.Pool | None = None


@asynccontextmanager
async def postgres_lifespan() -> AsyncIterator[None]:
    global _postgres_pool

    async with asyncpg.create_pool(
        user=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        database=settings.POSTGRES_DATABASE,
        host=settings.POSTGRES_HOST,
        port=settings.POSTGRES_PORT,
        min_size=1,
        max_size=5,
    ) as pool:
        _postgres_pool = pool
        try:
            yield
        finally:
            _postgres_pool = None


@asynccontextmanager
async def get_pg_connection() -> AsyncIterator[asyncpg.Connection]:
    if _postgres_pool is None:
        raise RuntimeError('Пул PostgreSQL доступен только внутри postgres_lifespan')

    async with _postgres_pool.acquire() as connection:
        yield connection
