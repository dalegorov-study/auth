"""Фейковая отправка аналитики для семинара 5 (задание 2).

Имитирует медленный внешний сервис: ждёт ANALYTICS_DELAY_S секунд
и дописывает событие в logs/analytics.jsonl.
"""

import asyncio
import json
from datetime import datetime, timezone

import settings


async def track_registration(user_id: int, email: str) -> None:
    await asyncio.sleep(settings.ANALYTICS_DELAY_S)

    settings.LOGS_DIR.mkdir(exist_ok=True)
    record = {
        'tracked_at': datetime.now(timezone.utc).isoformat(),
        'event': 'user.registered',
        'user_id': user_id,
        'email_domain': email.rsplit('@', 1)[-1],
    }
    with open(settings.LOGS_DIR / 'analytics.jsonl', 'a', encoding='utf-8') as file:
        file.write(json.dumps(record, ensure_ascii=False) + '\n')
