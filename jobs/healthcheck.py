"""Задание 1. Cron-мониторинг API.

Запуск из корня проекта: .venv/bin/python -m jobs.healthcheck
Каждый запуск делает один GET-запрос к сервису и дописывает строку JSON в logs/health.log.
Периодичность задаёт cron (см. jobs/crontab.example).
"""

import json
import sys
from typing import Any

import requests

import settings


HEALTH_URL = settings.SERVICE_URL.rstrip('/') + '/'
TIMEOUT_S = 3
LOG_FILE = settings.LOGS_DIR / 'health.log'


def check(url: str, timeout: float) -> dict[str, Any]:
    """Делает GET-запрос и возвращает результат проверки.

    TODO: верните словарь с полями
      checked_at  время проверки в ISO-формате (UTC);
      url         адрес проверки;
      ok          True, если сервис ответил 2xx;
      status      HTTP-статус (если ответ получен);
      error       текст ошибки (если запрос упал: сервис выключен, таймаут);
      latency_ms  время ответа в миллисекундах (time.perf_counter).
    Исключения requests наружу не выпускайте: недоступный сервис это результат, а не падение скрипта.
    """
    raise NotImplementedError


def write_log(record: dict[str, Any]) -> None:
    """TODO: допишите record одной строкой JSON в конец LOG_FILE."""
    raise NotImplementedError


def main() -> int:
    settings.LOGS_DIR.mkdir(exist_ok=True)

    # TODO (бонус): защититесь от наложения запусков через fcntl.flock на файл-замок.
    record = check(HEALTH_URL, TIMEOUT_S)
    write_log(record)
    print(json.dumps(record, ensure_ascii=False))
    return 0 if record['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
