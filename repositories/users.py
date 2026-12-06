import json
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import timedelta
from random import randint
from typing import Any, Mapping, Sequence

# from async_lru import alru_cache
from redis.asyncio import Redis
from redis.exceptions import RedisError

import settings
from clients.postgres import get_pg_connection
from clients.redis import get_redis_client
from errors import UserEmailAlreadyExistsError, UserNotFoundError
from models.users import UserModel
from repositories.outbox import OutboxPostgresStorage


@dataclass(frozen=True)
class UserPostgresStorage:
    async def insert(self, name: str, password: str, email: str) -> Mapping[str, Any]:
        query = '''
            INSERT INTO account (name, password, email)
            VALUES ($1, $2, $3)
            ON CONFLICT (email) DO NOTHING
            RETURNING *
        '''

        async with get_pg_connection() as connection:
            # Семинар 5, Outbox: аккаунт и событие о регистрации пишутся в одной транзакции.
            # Либо сохранятся оба, либо ни одного. В Kafka событие отправит jobs/outbox_relay.py.
            async with connection.transaction():
                row = await connection.fetchrow(query, name, password, email)
                if row is None:
                    raise UserEmailAlreadyExistsError()

                await OutboxPostgresStorage().insert(
                    connection,
                    topic=settings.USERS_TOPIC,
                    # Ключ определяет партицию: события одного пользователя идут по порядку.
                    key=str(row['id']),
                    payload={
                        'type': 'user.registered',
                        'user_id': row['id'],
                        'email': row['email'],
                        'name': row['name'],
                    },
                )
            return dict(row)

    async def delete(self, id: int) -> Mapping[str, Any]:
        query = '''
            DELETE FROM account
            WHERE id = $1::INTEGER
            RETURNING *
        '''

        async with get_pg_connection() as connection:
            row = await connection.fetchrow(query, id)

            if row:
                return dict(row)

            raise UserNotFoundError()

    async def select(self, id: int) -> Mapping[str, Any]:
        query = '''
            SELECT *
            FROM account
            WHERE id = $1::INTEGER
            LIMIT 1
        '''

        async with get_pg_connection() as connection:
            row = await connection.fetchrow(query, id)

            if row:
                return dict(row)

            raise UserNotFoundError()

    async def select_by_email_and_password(self, email: str, password: str) -> Mapping[str, Any]:
        query = '''
            SELECT *
            FROM account
            WHERE
                email = $1::TEXT
                AND password = $2::TEXT
            LIMIT 1
        '''

        async with get_pg_connection() as connection:
            row = await connection.fetchrow(query, email, password)

            if row:
                return dict(row)

            raise UserNotFoundError()

    async def select_many(self) -> Sequence[Mapping[str, Any]]:
        query = '''
            SELECT *
            FROM account
        '''

        async with get_pg_connection() as connection:
            rows = await connection.fetch(query)

            return [dict(row) for row in rows]

    async def update(self, id: int, **updates: Any) -> Mapping[str, Any]:
        keys, args = [], []

        for key, value in updates.items():
            keys.append(key)
            args.append(value)

        fields_str = ', '.join([f'{key} = ${i + 2}' for i, key in enumerate(keys)])

        query = f'''
            UPDATE account
            SET {fields_str}
            WHERE id = $1::INTEGER
            RETURNING *
        '''

        async with get_pg_connection() as connection:
            row = await connection.fetchrow(query, id, *args)

            if row:
                return dict(row)

            raise UserNotFoundError()


@dataclass(frozen=True)
class UserRedisStorage:
    USER_REDIS_TTL = timedelta(days=1)
    USER_REDIS_TTL_JITTER = timedelta(hours=6)

    client: Redis = field(default_factory=get_redis_client)

    async def select(self, user_id: int) -> Mapping[str, Any] | None:
        value = await self.client.get(self._key(user_id))
        return json.loads(value) if value is not None else None

    async def insert(self, user_id: int, raw_user: Mapping[str, Any]) -> None:
        jitter_seconds = int(self.USER_REDIS_TTL_JITTER.total_seconds())
        ttl = self.USER_REDIS_TTL + timedelta(seconds=randint(-jitter_seconds, jitter_seconds))
        await self.client.set(self._key(user_id), json.dumps(dict(raw_user)), ex=ttl)

    async def delete(self, user_id: int) -> None:
        await self.client.delete(self._key(user_id))

    @staticmethod
    def _key(user_id: int) -> str:
        return f'user.{user_id}'


@dataclass(frozen=True)
class UserRepository:
    user_storage: UserPostgresStorage = field(default_factory=UserPostgresStorage)
    user_redis_storage: UserRedisStorage = field(default_factory=UserRedisStorage)


    async def create(self, name: str, password: str, email: str) -> UserModel:
        raw_user = await self.user_storage.insert(
            name=name,
            password=password,
            email=email,
        )
        return UserModel(**raw_user)


    async def get_by_email_and_password(self, email: str, password: str) -> UserModel:
        raw_user = await self.user_storage.select_by_email_and_password(email, password)
        return UserModel(**raw_user)


    # Демо локального кэша.
    # @alru_cache(maxsize=128, ttl=10)
    async def get(self, user_id: int) -> UserModel:
        try:
            raw_user = await self.user_redis_storage.select(user_id)
            if raw_user is not None:
                return UserModel(**raw_user)
        except RedisError:
            pass

        raw_user = await self.user_storage.select(user_id)

        with suppress(RedisError):
            await self.user_redis_storage.insert(user_id, raw_user)

        return UserModel(**raw_user)


    async def delete(self, user_id: int) -> UserModel:
        raw_user = await self.user_storage.delete(user_id)
        await self.user_redis_storage.delete(user_id)
        return UserModel(**raw_user)


    async def update(self, user_id: int, **changes: Mapping[str, Any]) -> UserModel:
        raw_user = await self.user_storage.update(user_id, **changes)
        await self.user_redis_storage.delete(user_id)
        return UserModel(**raw_user)


    async def get_many(self) -> Sequence[UserModel]:
        return [
            UserModel(**raw_user)
            for raw_user
            in await self.user_storage.select_many()
        ]
