from typing import Any, Mapping, Generator
import pytest
from fastapi.testclient import TestClient
from main import app
from http import HTTPStatus

from clients.redis import get_redis_client

pytestmark = pytest.mark.integration

PASSWORD = 'qwerty'



@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_create_user(
    some_user: Mapping[str, Any],
    app_client: TestClient
):
    assert some_user['name'] == 'Иванов И.И.'
    assert type(some_user['id']) is int
    assert some_user['id'] > 0

    read_response = app_client.get(f'/users/{some_user["id"]}')
    read_user = read_response.json()

    assert read_response.status_code == HTTPStatus.OK
    assert read_user['id'] == some_user['id']
    assert read_user['name'] == some_user['name']


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_deactivate_user(
    app_client: TestClient,
    some_user: Mapping[str, Any]
):
    update_response = app_client.patch(f'/users/deactivate/{some_user["id"]}')
    assert update_response.status_code == HTTPStatus.OK, update_response.json()

    updated_user = update_response.json()
    assert updated_user['id'] == some_user['id']
    assert not updated_user['is_active']


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_delete_user(
    app_client: TestClient,
    some_user: Mapping[str, Any]
):
    delete_response = app_client.delete(f'/users/{some_user["id"]}')
    assert delete_response.status_code == HTTPStatus.OK, delete_response.json()

    deleted_user = delete_response.json()
    assert deleted_user['id'] == some_user['id']

    get_user = app_client.get(f'/users/{deleted_user["id"]}')
    assert get_user.status_code == HTTPStatus.NOT_FOUND


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_user_cache_invalidation(app_client: TestClient, some_user: Mapping[str, Any]):
    user_id = some_user['id']
    key = f'user.{user_id}'

    redis = get_redis_client()
    portal = app_client.portal
    assert portal is not None

    assert app_client.get(f'/users/{user_id}').json()['is_active']
    assert 18 * 3600 - 1 <= portal.call(redis.ttl, key) <= 30 * 3600

    assert app_client.patch(f'/users/deactivate/{user_id}').status_code == HTTPStatus.OK
    assert portal.call(redis.exists, key) == 0
    assert not app_client.get(f'/users/{user_id}').json()['is_active']
    assert portal.call(redis.exists, key) == 1

    assert app_client.delete(f'/users/{user_id}').status_code == HTTPStatus.OK
    assert portal.call(redis.exists, key) == 0


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_get_many_users(
    app_client: TestClient,
    some_user: Mapping[str, Any]
):
    get_users_response = app_client.get(f'/users')
    assert get_users_response.status_code == HTTPStatus.OK

    users = get_users_response.json()
    assert len(users) == 1
    assert 'password' not in users[0]

    delete_response = app_client.delete(f'/users/{some_user["id"]}')
    assert delete_response.status_code == HTTPStatus.OK, delete_response.json()

    get_users_response = app_client.get(f'/users')
    assert get_users_response.status_code == HTTPStatus.OK

    users = get_users_response.json()
    assert len(users) == 0


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_login_user(
    app_client: TestClient,
    some_user: Mapping[str, Any]
):
    app_client.cookies.clear()
    login_response = app_client.post(f'/login', json=dict(
        email=some_user['email'],
        password=PASSWORD,
    ))
    assert login_response.status_code == HTTPStatus.OK
    assert login_response.cookies['x-user-token']
    assert login_response.headers['x-refresh-token']

    logged_user = login_response.json()
    assert logged_user['id'] == some_user['id']

    profile_response = app_client.get('/profile/')
    assert profile_response.status_code == HTTPStatus.OK
    assert profile_response.json()['id'] == some_user['id']


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_get_profile(
    app_client: TestClient,
    some_user: Mapping[str, Any]
):
    get_response = app_client.get('/profile/')
    assert get_response.status_code == HTTPStatus.OK

    get_user = get_response.json()
    assert get_user['id'] == some_user['id']


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
def test_duplicate_email_returns_conflict(app_client: TestClient, some_user: Mapping[str, Any]):
    response = app_client.post('/users/', json={
        'name': 'Другой пользователь',
        'password': 'another-password',
        'email': some_user['email'],
    })
    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()['detail'] == 'Пользователь с таким email уже существует'

    original = app_client.get(f'/users/{some_user["id"]}')
    assert original.status_code == HTTPStatus.OK
    assert original.json() == some_user


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
@pytest.mark.parametrize('invalid_field', ['email', 'password'])
def test_login_invalid_credentials(
    app_client: TestClient, some_user: Mapping[str, Any], invalid_field: str,
):
    credentials = {'email': some_user['email'], 'password': PASSWORD}
    credentials[invalid_field] = 'invalid'
    response = app_client.post('/login', json=credentials)
    assert response.status_code == HTTPStatus.NOT_FOUND
    assert 'x-user-token' not in response.cookies
    assert 'x-refresh-token' not in response.headers


def test_login_requires_email(app_client: TestClient):
    response = app_client.post('/login', json={'name': 'someone', 'password': PASSWORD})
    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_user_ids_are_not_reused_after_deletion(app_client: TestClient):
    user_tokens = {}

    def create_user(name: str) -> int:
        response = app_client.post('/users/', json={
            'name': name,
            'password': PASSWORD,
            'email': f'{name}@example.com',
        })
        assert response.status_code == HTTPStatus.CREATED
        user_id = response.json()['id']
        assert type(user_id) is int
        login = app_client.post('/login', json={'email': response.json()['email'], 'password': PASSWORD})
        user_tokens[user_id] = login.cookies['x-user-token']
        return user_id

    try:
        first_id = create_user('first')
        second_id = create_user('second')
        assert second_id > first_id

        response = app_client.delete(f'/users/{second_id}')
        assert response.status_code == HTTPStatus.OK

        third_id = create_user('third')
        assert third_id > second_id
        response = app_client.get(f'/users/{first_id}')
        assert response.status_code == HTTPStatus.OK
        assert response.json()['name'] == 'first'

        users = app_client.get('/users/').json()
        assert {user['id'] for user in users} == {first_id, third_id}
    finally:
        for user_id, token in user_tokens.items():
            app_client.delete(
                f'/users/{user_id}',
                headers={'Cookie': f'x-user-token={token}'},
            )


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
@pytest.mark.parametrize(('method', 'path'), [
    ('GET', '/users/not-an-integer'),
    ('PATCH', '/users/deactivate/not-an-integer'),
    ('DELETE', '/users/not-an-integer'),
])
def test_invalid_user_id_in_path(
    app_client: TestClient, some_user: Mapping[str, Any], method: str, path: str,
):
    response = app_client.request(method, path)
    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.parametrize('name,password', [('Иванов И.И.', PASSWORD)])
@pytest.mark.parametrize('cookie', ['', 'x-user-token=invalid'])
def test_read_users_without_authorization(app_client: TestClient, some_user, cookie: str):
    headers = {'Cookie': cookie}
    assert some_user in app_client.get('/users/', headers=headers).json()
    assert app_client.get(f'/users/{some_user["id"]}', headers=headers).json() == some_user


@pytest.mark.parametrize(('method', 'path'), [
    ('GET', '/profile/'),
    ('GET', '/profile/details'),
    ('PUT', '/profile/details'),
    ('GET', '/profile/files'),
    ('POST', '/profile/files'),
    ('DELETE', '/profile/files/example.json'),
    ('PATCH', '/users/deactivate/1'),
    ('DELETE', '/users/1'),
])
@pytest.mark.parametrize('cookie', [None, 'x-user-id=1', 'x-user-token=invalid'])
def test_invalid_user_token(
    app_client: TestClient, method: str, path: str, cookie: str | None,
):
    headers = {} if cookie is None else {'Cookie': cookie}
    response = app_client.request(method, path, headers=headers)
    assert response.status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.parametrize(('method', 'path'), [
    ('GET', '/users/0'),
    ('GET', '/profile/'),
    ('PATCH', '/users/deactivate/0'),
    ('DELETE', '/users/0'),
])
def test_unknown_user_id(app_client: TestClient, unknown_user_token: str, method: str, path: str):
    response = app_client.request(method, path, headers={'Cookie': f'x-user-token={unknown_user_token}'})
    assert response.status_code == HTTPStatus.NOT_FOUND


@pytest.mark.parametrize('name', ['Иванов И.И.'])
@pytest.mark.parametrize('password', [PASSWORD])
@pytest.mark.parametrize(('method', 'path'), [
    ('PATCH', '/users/deactivate/{user_id}'),
    ('DELETE', '/users/{user_id}'),
])
def test_user_id_must_match_token(
    app_client: TestClient, some_user: Mapping[str, Any], method: str, path: str,
):
    user_id = some_user['id']
    response = app_client.request(
        method,
        path.format(user_id=user_id + 1),
    )
    assert response.status_code == HTTPStatus.FORBIDDEN

    response = app_client.get(f'/users/{user_id}')
    assert response.status_code == HTTPStatus.OK
    assert response.json()['is_active'] is True
