import asyncio
import random

import httpx

import settings
from clients.dependency import get_dependency_client
from observability.metrics import (
    DEPENDENCY_ATTEMPTS_TOTAL,
    DEPENDENCY_CALLS_TOTAL,
    DEPENDENCY_RETRIES_TOTAL,
)


class DependencyTemporaryError(Exception):
    """Временная ошибка: 5xx, 429, таймаут, обрыв соединения. Можно повторить."""


class DependencyPermanentError(Exception):
    """Постоянная ошибка: 4xx. Повтор не поможет, запрос останется тем же."""


# Задание 3: параметры «хороших» ретраев.
MAX_ATTEMPTS = 3
BACKOFF_BASE_S = 0.1
BACKOFF_CAP_S = 1.0
# Общий дедлайн на все попытки: клиент дольше ждать не будет.
CALL_DEADLINE_S = 2.0


async def call_once(client: httpx.AsyncClient) -> None:
    """Одна HTTP-попытка. Переводит ответ в успех или ошибку нужного типа."""
    try:
        response = await client.get('/work')
    except httpx.TransportError as error:  # таймауты и ошибки соединения
        DEPENDENCY_ATTEMPTS_TOTAL.labels('temporary_error').inc()
        raise DependencyTemporaryError(f'{type(error).__name__}') from error

    if response.status_code == 429 or response.status_code >= 500:
        DEPENDENCY_ATTEMPTS_TOTAL.labels('temporary_error').inc()
        raise DependencyTemporaryError(f'HTTP {response.status_code}')
    if response.status_code >= 400:
        DEPENDENCY_ATTEMPTS_TOTAL.labels('permanent_error').inc()
        raise DependencyPermanentError(f'HTTP {response.status_code}')

    DEPENDENCY_ATTEMPTS_TOTAL.labels('ok').inc()


async def call_with_bad_retries(client: httpx.AsyncClient) -> None:
    """Плохая стратегия: 5 попыток подряд без паузы. Устраивает retry storm."""
    attempts = 5
    for attempt in range(1, attempts + 1):
        try:
            return await call_once(client)
        except (DependencyTemporaryError, DependencyPermanentError):
            if attempt == attempts:
                raise
            DEPENDENCY_RETRIES_TOTAL.inc()


def backoff_delay(attempt: int) -> float:
    """Пауза перед повторной попыткой номер attempt + 1."""
    # TODO (семинар 7, задание 3): exponential backoff с jitter,
    # не больше BACKOFF_CAP_S.
    raise NotImplementedError


async def call_with_good_retries(client: httpx.AsyncClient) -> None:
    """Хорошая стратегия ретраев (RETRY_MODE=good)."""
    # TODO (семинар 7, задание 3):
    # - не больше MAX_ATTEMPTS попыток;
    # - ретраим только DependencyTemporaryError, 4xx (DependencyPermanentError) — нет;
    # - между попытками пауза backoff_delay(attempt), считайте ретраи в DEPENDENCY_RETRIES_TOTAL;
    # - все попытки вместе укладываются в CALL_DEADLINE_S.
    raise NotImplementedError


async def call_dependency() -> None:
    client = get_dependency_client()
    try:
        if settings.RETRY_MODE == 'good':
            await call_with_good_retries(client)
        else:
            await call_with_bad_retries(client)
    except Exception:
        DEPENDENCY_CALLS_TOTAL.labels('error').inc()
        raise
    DEPENDENCY_CALLS_TOTAL.labels('ok').inc()
