from dataclasses import dataclass
from models.users import UserModel
from typing import Mapping
from typing import Any
from typing import Sequence
from errors import UserNotFoundError, UserEmailAlreadyExistsError
from clients.postgres import get_pg_connection
from repositories.outbox import OutboxPostgresStorage
import settings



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
class UserRepository:
    user_storage: UserPostgresStorage = UserPostgresStorage()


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


    async def get(self, user_id: int) -> UserModel:
        raw_user = await self.user_storage.select(user_id)
        return UserModel(**raw_user)


    async def delete(self, user_id: int) -> UserModel:
        raw_user = await self.user_storage.delete(user_id)
        return UserModel(**raw_user)


    async def update(self, user_id: int, **changes: Mapping[str, Any]) -> UserModel:
        raw_user = await self.user_storage.update(user_id, **changes)
        return UserModel(**raw_user)


    async def get_many(self) -> Sequence[UserModel]:
        return [
            UserModel(**raw_user)
            for raw_user
            in await self.user_storage.select_many()
        ]
