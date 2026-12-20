import logging

import uvicorn
from fastapi import Request, status
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from application import app
from errors import UnauthorizedError
from middleware.auth import AuthMiddleware, unauthorized_error_handler
from observability.middleware import PrometheusMiddleware
from routers.demo import router as demo_router
from routers.profile import router as profile_router
from routers.users import router as user_router, root_router


logger = logging.getLogger(__name__)


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        'Необработанная ошибка при %s %s',
        request.method,
        request.url.path,
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={'detail': 'Внутренняя ошибка сервера. Попробуйте повторить запрос позже.'},
    )


@app.get("/")
async def root():
    return {'message': 'Hello World'}


app.add_exception_handler(UnauthorizedError, unauthorized_error_handler)
app.add_middleware(AuthMiddleware)

# Семинар 7: метрики для Prometheus.
app.add_middleware(PrometheusMiddleware)


@app.get('/metrics', include_in_schema=False)
async def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


app.include_router(demo_router, prefix='/demo')
app.include_router(profile_router, prefix='/profile')
app.include_router(user_router, prefix='/users')
app.include_router(root_router)



if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)
