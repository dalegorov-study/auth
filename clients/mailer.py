"""Фейковый почтовый клиент для семинара 5.

Письма никуда не уходят, а дописываются строкой в logs/emails.jsonl.
Домены для демонстрации ошибок:
- *@flaky.test: первые две попытки для адреса падают с TemporaryMailError, третья проходит;
- *@fail.test: всегда InvalidRecipientError (poison message).
"""

import asyncio
import json
from collections import Counter
from datetime import datetime, timezone

import settings
from errors import InvalidRecipientError, TemporaryMailError


FLAKY_FAILURES_PER_ADDRESS = 2
_attempts_by_address: Counter[str] = Counter()


async def send_welcome_email(event_id: str, email: str, name: str) -> None:
    await asyncio.sleep(settings.MAIL_DELAY_S)

    if email.endswith('@fail.test'):
        raise InvalidRecipientError(f'Почтовый ящик {email} не существует')

    if email.endswith('@flaky.test'):
        _attempts_by_address[email] += 1
        if _attempts_by_address[email] <= FLAKY_FAILURES_PER_ADDRESS:
            raise TemporaryMailError(f'SMTP-сервер не ответил для {email}')

    settings.LOGS_DIR.mkdir(exist_ok=True)
    record = {
        'sent_at': datetime.now(timezone.utc).isoformat(),
        'event_id': event_id,
        'to': email,
        'subject': f'Добро пожаловать, {name}!',
    }
    with open(settings.LOGS_DIR / 'emails.jsonl', 'a', encoding='utf-8') as file:
        file.write(json.dumps(record, ensure_ascii=False) + '\n')
