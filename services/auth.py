from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt

import settings
from errors import RefreshTokenNotFoundError, UnauthorizedError, UserNotFoundError
from models.users import UserModel
from repositories.auth import AuthRepository
from services.users import UserService


@dataclass(frozen=True)
class AuthService:
    user_service: UserService = field(default_factory=UserService)
    auth_repo: AuthRepository = field(default_factory=AuthRepository)

    _JWT_ALGORITHM = 'HS256'
    _USER_TOKEN_TYPE = 'user'
    _REFRESH_TOKEN_TYPE = 'refresh'
    _USER_TOKEN_TTL = timedelta(days=1)
    _REFRESH_TOKEN_TTL = timedelta(days=2)

    async def login(self, email: str, password: str) -> tuple[UserModel, str, str]:
        user = await self.user_service.login(email, password)
        user_token, refresh_token = await self._issue_tokens(user)
        return user, user_token, refresh_token

    async def refresh_token(self, old_refresh_token: str) -> tuple[str, str]:
        user_id = self._verify_refresh_token(old_refresh_token)
        try:
            user = await self.user_service.get(user_id)
            token_user_id = await self.auth_repo.pop(old_refresh_token)
        except (UserNotFoundError, RefreshTokenNotFoundError):
            raise UnauthorizedError() from None

        if token_user_id != user_id:
            raise UnauthorizedError()

        return await self._issue_tokens(user)

    @classmethod
    def verify_user_token(cls, token: str) -> int:
        return cls._verify_token(token, cls._USER_TOKEN_TYPE)

    @classmethod
    def _verify_refresh_token(cls, token: str) -> int:
        return cls._verify_token(token, cls._REFRESH_TOKEN_TYPE)

    async def _issue_tokens(self, user: UserModel) -> tuple[str, str]:
        if not user.is_active:
            raise UnauthorizedError()

        user_token = self._build_token(user.id, self._USER_TOKEN_TYPE, self._USER_TOKEN_TTL)
        refresh_token = self._build_token(user.id, self._REFRESH_TOKEN_TYPE, self._REFRESH_TOKEN_TTL)
        await self.auth_repo.save(refresh_token, user.id, self._REFRESH_TOKEN_TTL)
        return user_token, refresh_token

    @staticmethod
    def _build_token(user_id: int, token_type: str, ttl: timedelta) -> str:
        payload = {
            'user_id': user_id,
            'type': token_type,
            'exp': datetime.now(UTC) + ttl,
            'jti': uuid4().hex,
        }
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=AuthService._JWT_ALGORITHM)

    @staticmethod
    def _verify_token(token: str, token_type: str) -> int:
        if not token:
            raise UnauthorizedError()

        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET,
                algorithms=[AuthService._JWT_ALGORITHM],
                options={'require': ['exp', 'user_id', 'type']},
            )
        except jwt.InvalidTokenError:
            raise UnauthorizedError() from None

        if payload['type'] != token_type or type(payload['user_id']) is not int:
            raise UnauthorizedError()
        return payload['user_id']
