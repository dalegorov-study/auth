"""Сценарий семинара 5: .venv/bin/python check_jobs.py

Перед запуском должны работать сервис (python main.py), relay (python -m jobs.outbox_relay)
и consumer (python -m jobs.consumer).

1. Регистрирует трёх пользователей: обычного, *@flaky.test и *@fail.test, и замеряет время ответа.
2. Повторно ставит событие первого пользователя в очередь outbox, чтобы проверить идемпотентность.
3. Удаляет созданных пользователей (флаг --keep оставляет их).
"""

import argparse
import asyncio
import time
from uuid import uuid4

import requests

import settings
from clients.postgres import get_pg_connection, postgres_lifespan


BASE_URL = settings.SERVICE_URL.rstrip('/')
TIMEOUT = 10
FAST_RESPONSE_MS = 100


def register(session: requests.Session, email: str) -> dict:
    started = time.perf_counter()
    response = session.post(
        f'{BASE_URL}/users/',
        json={'name': email.split('@')[0], 'password': 'study-password', 'email': email},
        timeout=TIMEOUT,
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    response.raise_for_status()
    user = response.json()
    verdict = 'быстро' if elapsed_ms < FAST_RESPONSE_MS else 'МЕДЛЕННО: аналитика всё ещё в запросе?'
    print(f'POST /users/ {email} → {response.status_code}, {elapsed_ms:.0f} мс ({verdict})')
    return user


async def republish(user_id: int) -> None:
    async with postgres_lifespan(), get_pg_connection() as connection:
        await connection.execute(
            "UPDATE outbox SET published_at = NULL WHERE key = $1::TEXT",
            str(user_id),
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--keep', action='store_true', help='не удалять созданных пользователей')
    args = parser.parse_args()

    suffix = uuid4().hex[:8]
    emails = [f'ok-{suffix}@example.com', f'retry-{suffix}@flaky.test', f'poison-{suffix}@fail.test']

    with requests.Session() as session:
        print('\n=== 1. Регистрация ===')
        users = [register(session, email) for email in emails]

        print('\n=== 2. Повторная публикация события первого пользователя ===')
        time.sleep(3)
        asyncio.run(republish(users[0]['id']))
        print(f'Событие пользователя {users[0]["id"]} снова в outbox, relay отправит его ещё раз')

        print('\nПодождите 10–15 секунд и проверьте:')
        print(f'  logs/emails.jsonl: ровно одно письмо для {emails[0]} и одно для {emails[1]}')
        print(f'  логи consumer: «Дубль event_id=...» и три попытки для {emails[1]}')
        print(f'  топик {settings.USERS_DLQ_TOPIC}: одно сообщение для {emails[2]} с InvalidRecipientError')

        if not args.keep:
            time.sleep(12)
            print('\n=== 3. Удаление пользователей ===')
            for user in users:
                session.post(
                    f'{BASE_URL}/login',
                    json={'email': user['email'], 'password': 'study-password'},
                    timeout=TIMEOUT,
                ).raise_for_status()
                response = session.delete(
                    f'{BASE_URL}/users/{user["id"]}',
                    timeout=TIMEOUT,
                )
                print(f'DELETE /users/{user["id"]} → {response.status_code}')


if __name__ == '__main__':
    try:
        main()
    except requests.RequestException as error:
        raise SystemExit(f'Не удалось выполнить HTTP-запрос: {error}\nУбедитесь, что сервис запущен: python main.py')
