from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import asyncpg

import settings
from observability.metrics import PG_POOL_SIZE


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
        max_size=settings.PG_POOL_MAX,
    ) as pool:
        _postgres_pool = pool
        PG_POOL_SIZE.set(settings.PG_POOL_MAX)
        try:
            yield
        finally:
            _postgres_pool = None


@asynccontextmanager
async def get_pg_connection() -> AsyncIterator[asyncpg.Connection]:
    if _postgres_pool is None:
        raise RuntimeError('Пул PostgreSQL доступен только внутри postgres_lifespan')

    # TODO (семинар 7, задание 2): метрики насыщения пула.
    # - PG_POOL_WAITERS: +1 перед acquire, -1 после (в том числе если acquire упал);
    # - PG_POOL_ACQUIRE_SECONDS: сколько ждали соединение;
    # - PG_POOL_IN_USE: +1 после acquire, -1 после release.
    # Потом добавьте таймаут ожидания из settings.PG_POOL_ACQUIRE_TIMEOUT_S (0 — без таймаута).
    async with _postgres_pool.acquire() as connection:
        if settings.DB_SLEEP_MS > 0:
            # Демо: «медленная» база, каждый запрос держит соединение дольше.
            await connection.execute('SELECT pg_sleep($1)', settings.DB_SLEEP_MS / 1000)
        yield connection
