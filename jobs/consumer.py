"""Задание 3.2–3.4. Consumer событий user.registered: отправляет приветственное письмо.

Запуск из корня проекта: .venv/bin/python -m jobs.consumer
"""

import asyncio
import json
import logging
from typing import Any

import asyncpg
from aiokafka import AIOKafkaProducer, ConsumerRecord

import settings
from clients.kafka import get_kafka_consumer, get_kafka_producer
from clients.mailer import send_welcome_email
from clients.postgres import get_pg_connection, postgres_lifespan


MAX_ATTEMPTS = 3
BACKOFF_BASE_S = 0.5
BACKOFF_CAP_S = 10.0

logger = logging.getLogger('consumer')


def parse_event(raw: bytes) -> dict[str, Any]:
    return json.loads(raw.decode('utf-8'))


async def handle_event(connection: asyncpg.Connection, event: dict[str, Any]) -> bool:
    """Обрабатывает событие. Возвращает False, если оно уже было обработано.

    TODO (задание 3.2, идемпотентность): сейчас повторное событие отправит второе письмо.
    В одной транзакции вставьте event_id в processed_events (ON CONFLICT DO NOTHING RETURNING event_id).
    Если строка не вставилась, это дубль: письмо не отправляйте и верните False.
    """
    await send_welcome_email(event['event_id'], event['email'], event['name'])
    return True


def backoff_delay(attempt: int) -> float:
    """TODO (задание 3.3): пауза перед повтором: min(cap, base·2^(attempt-1)) + jitter до base."""
    raise NotImplementedError


async def handle_with_retry(connection: asyncpg.Connection, event: dict[str, Any]) -> bool:
    """TODO (задание 3.3): повторяйте handle_event до MAX_ATTEMPTS раз с паузой backoff_delay,
    но только для errors.TemporaryMailError. Остальные ошибки повторять бесполезно.
    """
    return await handle_event(connection, event)


async def send_to_dlq(
    producer: AIOKafkaProducer,
    msg: ConsumerRecord,
    error: Exception,
    attempts: int,
) -> None:
    """TODO (задание 3.4): отправьте в settings.USERS_DLQ_TOPIC сообщение с полями
    error_type, error, attempts, failed_at, source (topic, partition, offset) и original (msg.value).
    Ключ оставьте тем же, что у исходного сообщения.
    """
    raise NotImplementedError


async def process_message(
    connection: asyncpg.Connection,
    dlq_producer: AIOKafkaProducer,
    msg: ConsumerRecord,
) -> None:
    key = msg.key.decode('utf-8') if msg.key else None
    logger.info('Получено сообщение: partition=%s offset=%s key=%s', msg.partition, msg.offset, key)

    try:
        event = parse_event(msg.value)
        if event['type'] != 'user.registered':
            return
        processed = await handle_with_retry(connection, event)
        logger.info('Обработано: %s (новое=%s)', event['event_id'], processed)
    except Exception as error:
        logger.error('Не удалось обработать сообщение: %s', error)
        # TODO (задание 3.4): отправьте сообщение в DLQ через send_to_dlq.
        # Сейчас упавшее сообщение просто теряется после коммита.


async def main() -> None:
    async with (
        postgres_lifespan(),
        get_pg_connection() as connection,
        get_kafka_producer() as dlq_producer,
        get_kafka_consumer(settings.USERS_TOPIC, settings.CONSUMER_GROUP) as consumer,
    ):
        logger.info('Читаем %s в группе %s', settings.USERS_TOPIC, settings.CONSUMER_GROUP)
        async for msg in consumer:
            await process_message(connection, dlq_producer, msg)
            # Коммит после обработки: если воркер упадёт раньше, сообщение придёт снова.
            await consumer.commit()


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(name)s] %(message)s')
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
