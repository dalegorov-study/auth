from unittest.mock import AsyncMock

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from errors import UserNotFoundError
from models.users import UserModel
from repositories.users import UserPostgresStorage, UserRedisStorage, UserRepository


pytestmark = pytest.mark.anyio


@pytest.fixture
def user_data():
    return {
        'id': 42,
        'name': 'Иванов И.И.',
        'password': 'secret',
        'email': 'ivanov@example.com',
        'is_active': True,
    }


@pytest.fixture
def postgres(user_data):
    storage = AsyncMock(spec=UserPostgresStorage)
    storage.select.return_value = user_data
    return storage


@pytest.fixture
def redis():
    storage = AsyncMock(spec=UserRedisStorage)
    storage.select.return_value = None
    return storage


@pytest.fixture
def repository(postgres, redis):
    return UserRepository(user_storage=postgres, user_redis_storage=redis)


async def test_user_repo_get_from_postgres_and_fills_redis(repository, postgres, redis, user_data):
    user_id = user_data['id']

    assert await repository.get(user_id) == UserModel(**user_data)
    redis.select.assert_awaited_once_with(user_id)
    postgres.select.assert_awaited_once_with(user_id)
    redis.insert.assert_awaited_once_with(user_id, user_data)


async def test_user_repo_only_redis_on_cache_hit(repository, postgres, redis, user_data):
    redis.select.return_value = user_data
    user_id = user_data['id']

    assert await repository.get(user_id) == UserModel(**user_data)
    redis.select.assert_awaited_once_with(user_id)
    postgres.select.assert_not_awaited()
    redis.insert.assert_not_awaited()


async def test_user_repo_get_falls_back_to_postgres_when_redis_unavailable(repository, postgres, redis, user_data):
    user_id = user_data['id']
    redis.select.side_effect = RedisConnectionError
    redis.insert.side_effect = RedisConnectionError

    assert await repository.get(user_id) == UserModel(**user_data)
    postgres.select.assert_awaited_once_with(user_id)
    redis.insert.assert_awaited_once_with(user_id, user_data)


async def test_user_repo_update_invalidates_cache(repository, postgres, redis, user_data):
    user_id = user_data['id']
    updated_data = {**user_data, 'is_active': False}
    postgres.update.return_value = updated_data

    assert await repository.update(user_id, is_active=False) == UserModel(**updated_data)
    postgres.update.assert_awaited_once_with(user_id, is_active=False)
    redis.delete.assert_awaited_once_with(user_id)


async def test_user_repo_delete_invalidates_cache(repository, postgres, redis, user_data):
    user_id = user_data['id']
    postgres.delete.return_value = user_data

    assert await repository.delete(user_id) == UserModel(**user_data)
    postgres.delete.assert_awaited_once_with(user_id)
    redis.delete.assert_awaited_once_with(user_id)


async def test_user_repo_failed_update_preserves_cache(repository, postgres, redis, user_data):
    user_id = user_data['id']
    redis.select.return_value = user_data
    await repository.get(user_id)
    postgres.update.side_effect = UserNotFoundError

    with pytest.raises(UserNotFoundError):
        await repository.update(user_id, is_active=False)

    redis.delete.assert_not_awaited()


async def test_user_repo_failed_delete_preserves_cache(repository, postgres, redis, user_data):
    user_id = user_data['id']
    redis.select.return_value = user_data
    await repository.get(user_id)
    postgres.delete.side_effect = UserNotFoundError

    with pytest.raises(UserNotFoundError):
        await repository.delete(user_id)

    redis.delete.assert_not_awaited()
