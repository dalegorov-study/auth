"""Сервис-зависимость для семинара 7: внешний API, который иногда падает и тормозит.

Поведение задаётся переменными окружения (см. .env и docker-compose.yml):
- DEPENDENCY_FAIL_RATE — доля запросов, на которые сервис отвечает 503 (0.0–1.0);
- DEPENDENCY_SLEEP_MS — искусственная задержка ответа в миллисекундах.
"""

import os
import random
import time

import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest


FAIL_RATE = float(os.getenv('DEPENDENCY_FAIL_RATE', '0.0'))
SLEEP_MS = int(os.getenv('DEPENDENCY_SLEEP_MS', '0'))

app = FastAPI(title='dependency')

DEP_REQUESTS_TOTAL = Counter(
    'dep_requests_total',
    'Запросы, которые получила зависимость',
    ['status'],
)
DEP_REQUEST_DURATION_SECONDS = Histogram(
    'dep_request_duration_seconds',
    'Время обработки запроса зависимостью',
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.5, 1, 2, 5),
)


@app.get('/health')
async def health():
    return {'ok': True}


@app.get('/work')
async def work():
    start = time.perf_counter()
    try:
        if SLEEP_MS > 0:
            # TODO (семинар 7, задание 4): эта задержка блокирует event loop.
            # Пока один запрос «спит», остальные ждут своей очереди. Исправьте.
            time.sleep(SLEEP_MS / 1000)

        if random.random() < FAIL_RATE:
            DEP_REQUESTS_TOTAL.labels(status='503').inc()
            return JSONResponse(status_code=503, content={'error': 'temporary'})

        DEP_REQUESTS_TOTAL.labels(status='200').inc()
        return {'ok': True}
    finally:
        DEP_REQUEST_DURATION_SECONDS.observe(time.perf_counter() - start)


@app.get('/metrics')
async def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=8004)
