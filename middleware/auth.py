import re

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from errors import UnauthorizedError
from services.auth import AuthService


async def unauthorized_error_handler(request: Request, exc: UnauthorizedError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={'detail': 'Пользователь не авторизован'},
    )


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        if path.startswith('/demo/'):
            return await call_next(request)

        if request.method == 'POST' and path.rstrip('/') in ('/users', '/login', '/refresh_token'):
            return await call_next(request)

        if request.method == 'GET' and (
            path in ('/', '/metrics', '/docs', '/redoc', '/openapi.json')
            or re.fullmatch(r'/users(?:/[0-9]+)?/?', path)
        ):
            return await call_next(request)

        try:
            request.state.user_id = AuthService.verify_user_token(request.cookies.get('x-user-token', ''))
        except UnauthorizedError as error:
            return await unauthorized_error_handler(request, error)

        return await call_next(request)
