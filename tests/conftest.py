import os

# Семинар 5: в тестах не ждём искусственную задержку аналитики.
# Задаётся до импорта settings: dotenv не перезаписывает уже заданные переменные.
os.environ.setdefault('ANALYTICS_DELAY_S', '0')

from datetime import timedelta
from typing import Any, Mapping, Generator
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from main import app
from http import HTTPStatus
from services.auth import AuthService


@pytest.fixture
def anyio_backend():
    return 'asyncio'


@pytest.fixture
def app_client() -> Generator[TestClient, None, None]:
    with TestClient(app) as client:
        yield client


@pytest.fixture
def unknown_user_token() -> str:
    return AuthService._build_token(0, AuthService._USER_TOKEN_TYPE, timedelta(minutes=1))


@pytest.fixture(scope='function')
def some_user(
    app_client: TestClient,
    name: str,
    password: str,
) -> Generator[Mapping[str, Any], None, None]:
    email_prefix = name.lower().replace('.', '_').replace(' ', '_')
    create_response = app_client.post('/users', json=dict(
        name=name,
        password=password,
        email=f'{email_prefix}-{uuid4().hex[:10]}@example.com'
    ))
    created_user = create_response.json()

    assert create_response.status_code == HTTPStatus.CREATED
    login_response = app_client.post('/login', json={
        'email': created_user['email'],
        'password': password,
    })
    assert login_response.status_code == HTTPStatus.OK
    yield created_user

    deleted_response = app_client.delete(f'/users/{created_user["id"]}')
    assert deleted_response.status_code == HTTPStatus.OK or deleted_response.status_code == HTTPStatus.NOT_FOUND
