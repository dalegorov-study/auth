from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        # TODO (семинар 7, задание 1): соберите RED-метрики каждого запроса
        # (метрики объявляются в observability/metrics.py):
        # - запросы к /metrics не считаем;
        # - http_in_flight_requests: +1 в начале, -1 в конце, даже если обработчик упал;
        # - замерьте длительность (time.perf_counter) и запишите в http_request_duration_seconds;
        # - увеличьте http_requests_total с method, path и status ответа.
        #   Если ответа нет из-за исключения, считайте статус 500.
        return await call_next(request)
