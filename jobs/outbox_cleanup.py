"""Бонус. Чистка outbox по расписанию с distributed lock.

Запуск из корня проекта: .venv/bin/python -m jobs.outbox_cleanup
Если запустить две копии одновременно, работу сделает только одна:
вторая не получит advisory lock в PostgreSQL и сразу выйдет.
"""

import asyncio
from datetime import timedelta

from clients.postgres import get_pg_connection


LOCK_ID = 5_000_001
KEEP_PUBLISHED = timedelta(days=1)
# Пауза, чтобы на семинаре успеть запустить вторую копию и увидеть, что lock занят.
DEMO_HOLD_S = 10


async def main() -> int:
    # TODO (бонус):
    # 1. Возьмите lock: SELECT pg_try_advisory_lock(LOCK_ID). Если вернулся False, выйдите.
    # 2. Удалите из outbox опубликованные строки старше KEEP_PUBLISHED.
    # 3. Подождите DEMO_HOLD_S и запустите вторую копию в соседнем терминале.
    # 4. В finally снимите lock: SELECT pg_advisory_unlock(LOCK_ID).
    raise NotImplementedError
    return 0


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
