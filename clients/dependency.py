from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx

import settings


# Один клиент на всё приложение: соединения к зависимости переиспользуются.
# Если создавать AsyncClient на каждый вызов, каждый запрос открывает новое TCP-соединение.
_dependency_client: httpx.AsyncClient | None = None

# Таймаут одной попытки. Без него зависший ответ держал бы запрос бесконечно.
ATTEMPT_TIMEOUT_S = 1.0


@asynccontextmanager
async def dependency_lifespan() -> AsyncIterator[None]:
    global _dependency_client

    async with httpx.AsyncClient(
        base_url=settings.DEPENDENCY_URL,
        timeout=httpx.Timeout(ATTEMPT_TIMEOUT_S),
        limits=httpx.Limits(max_connections=100),
    ) as client:
        _dependency_client = client
        try:
            yield
        finally:
            _dependency_client = None


def get_dependency_client() -> httpx.AsyncClient:
    if _dependency_client is None:
        raise RuntimeError('Клиент зависимости доступен только во время работы приложения')
    return _dependency_client
