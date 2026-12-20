import os

# Семинар 5: в тестах не ждём искусственную задержку аналитики.
# Задаётся до импорта settings: dotenv не перезаписывает уже заданные переменные.
os.environ.setdefault('ANALYTICS_DELAY_S', '0')

from typing import Any, Mapping, Generator
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from main import app
from http import HTTPStatus


@pytest.fixture
def anyio_backend():
    return 'asyncio'


@pytest.fixture
def app_client() -> Generator[TestClient, None, None]:
    with TestClient(app) as client:
        yield client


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
    yield created_user

    deleted_response = app_client.delete(
        f'/users/{created_user["id"]}',
        cookies={
            'x-user-id': str(created_user['id'])
        },
    )
    assert deleted_response.status_code == HTTPStatus.OK or deleted_response.status_code == HTTPStatus.NOT_FOUND
