"""Метрики сервиса для Prometheus. Отдаются ручкой GET /metrics."""

import psutil
from prometheus_client import Counter, Gauge, Histogram


# --- HTTP (задание 1) ---

# TODO (семинар 7, задание 1): объявите метрики HTTP-запросов (RED):
# - http_requests_total — Counter с лейблами method, path, status;
# - http_request_duration_seconds — Histogram с лейблами method, path и своими бакетами;
# - http_in_flight_requests — Gauge без лейблов: сколько запросов обрабатывается сейчас.
# Имена должны совпадать: по ним построен дашборд в Grafana.


# --- Пул PostgreSQL (задание 2) ---

PG_POOL_SIZE = Gauge('pg_pool_size', 'Максимальный размер пула PostgreSQL')
PG_POOL_IN_USE = Gauge('pg_pool_in_use', 'Занятые соединения пула PostgreSQL')
PG_POOL_WAITERS = Gauge('pg_pool_waiters', 'Корутины, которые ждут свободное соединение')
PG_POOL_ACQUIRE_SECONDS = Histogram(
    'pg_pool_acquire_seconds',
    'Сколько ждали свободное соединение из пула',
    buckets=(0.001, 0.005, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 30),
)


# --- Зависимость и ретраи (задание 3) ---

DEPENDENCY_CALLS_TOTAL = Counter(
    'dependency_calls_total',
    'Вызовы зависимости из ручки: итог после всех попыток',
    ['result'],
)
DEPENDENCY_ATTEMPTS_TOTAL = Counter(
    'dependency_attempts_total',
    'Отдельные HTTP-попытки к зависимости',
    ['outcome'],
)
DEPENDENCY_RETRIES_TOTAL = Counter(
    'dependency_retries_total',
    'Повторные попытки к зависимости',
)


# --- Память процесса (демо утечки) ---
# Стандартная метрика process_resident_memory_bytes работает только на Linux,
# а сервис на семинаре запускается локально, в том числе на macOS.

_process = psutil.Process()
APP_MEMORY_RSS_BYTES = Gauge('app_memory_rss_bytes', 'Resident set size процесса сервиса')
APP_MEMORY_RSS_BYTES.set_function(lambda: _process.memory_info().rss)
