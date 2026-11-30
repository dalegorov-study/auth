"""Задание 3.1. Outbox relay: переносит события из таблицы outbox в Kafka.

Запуск из корня проекта: .venv/bin/python -m jobs.outbox_relay
"""

import asyncio
import logging

from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaError

from clients.kafka import get_kafka_producer
from clients.postgres import get_pg_connection
from repositories.outbox import OutboxPostgresStorage


BATCH_SIZE = 100
POLL_INTERVAL_S = 1.0
RECONNECT_INTERVAL_S = 5.0

logger = logging.getLogger('outbox_relay')
outbox = OutboxPostgresStorage()


async def publish_batch(producer: AIOKafkaProducer, limit: int = BATCH_SIZE) -> int:
    """Публикует до limit неотправленных событий и возвращает их число.

    TODO:
    1. Откройте соединение (get_pg_connection) и транзакцию (connection.transaction()).
    2. Возьмите строки через outbox.select_unpublished_for_update(connection, limit).
    3. Каждую отправьте: producer.send_and_wait(row['topic'], key=row['key'], value=row['payload']).
    4. Отметьте отправленные через outbox.mark_published(connection, ids).

    Подумайте: что будет с событиями, если Kafka упадёт на шаге 3?
    А если процесс упадёт между шагами 3 и 4?
    """
    raise NotImplementedError


async def main() -> None:
    while True:
        try:
            async with get_kafka_producer() as producer:
                logger.info('Relay запущен')
                while True:
                    published = await publish_batch(producer)
                    if published == 0:
                        await asyncio.sleep(POLL_INTERVAL_S)
        except KafkaError as error:
            logger.warning('Kafka недоступна (%s), повтор через %s с', error, RECONNECT_INTERVAL_S)
            await asyncio.sleep(RECONNECT_INTERVAL_S)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(name)s] %(message)s')
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
