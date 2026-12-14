"""Ручки для демо надёжности на семинаре 7. В настоящем сервисе их бы не было."""

from fastapi import APIRouter, HTTPException, status

import settings
from services.dependency import DependencyPermanentError, DependencyTemporaryError, call_dependency


router = APIRouter()

# Сюда /demo/leak складывает данные и никогда их не удаляет.
_LEAK_BUCKET: list[bytes] = []


@router.get('/dependency')
async def demo_dependency() -> dict:
    """Вызов зависимости с ретраями. Стратегия задаётся RETRY_MODE в .env."""
    try:
        await call_dependency()
    except (DependencyTemporaryError, DependencyPermanentError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f'Зависимость недоступна: {error}',
        )
    return {'ok': True}


@router.get('/leak')
async def demo_leak(kb: int = 256) -> dict:
    """Искусственная утечка памяти: каждый вызов оставляет в памяти kb килобайт."""
    if not settings.LEAK_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Утечка выключена: задайте LEAK_ENABLED=1 в .env и перезапустите сервис',
        )
    _LEAK_BUCKET.append(b'x' * (kb * 1024))
    return {'leaked_kb_total': sum(len(chunk) for chunk in _LEAK_BUCKET) // 1024}
