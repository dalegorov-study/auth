from dataclasses import dataclass, field
from datetime import timedelta

from redis.asyncio import Redis

from clients.redis import get_redis_client
from errors import RefreshTokenNotFoundError


@dataclass(frozen=True)
class AuthRedisStorage:
    client: Redis = field(default_factory=get_redis_client)

    async def insert(self, refresh_token: str, user_id: int, ttl: timedelta) -> None:
        await self.client.set(self._key(refresh_token), user_id, ex=ttl)

    async def pop(self, refresh_token: str) -> str:
        # GETDEL атомарно получает и возвращает значение по ключу
        user_id = await self.client.getdel(self._key(refresh_token))
        if user_id is None:
            raise RefreshTokenNotFoundError()
        return user_id

    @staticmethod
    def _key(refresh_token: str) -> str:
        return f'refresh_token.{refresh_token}'


@dataclass(frozen=True)
class AuthRepository:
    redis_storage: AuthRedisStorage = field(default_factory=AuthRedisStorage)

    async def save(self, refresh_token: str, user_id: int, ttl: timedelta) -> None:
        await self.redis_storage.insert(refresh_token, user_id, ttl)

    async def pop(self, refresh_token: str) -> int:
        user_id = await self.redis_storage.pop(refresh_token)
        return int(user_id)
