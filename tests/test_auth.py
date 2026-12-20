from datetime import UTC, datetime, timedelta
from http import HTTPStatus

import jwt
import pytest
from fastapi.testclient import TestClient

import settings
from errors import UnauthorizedError
from services.auth import AuthService


def test_expired_user_token():
    expired_at = datetime.now(UTC) - timedelta(minutes=1)
    payload = {'user_id': 1, 'type': AuthService._USER_TOKEN_TYPE, 'exp': expired_at}
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=AuthService._JWT_ALGORITHM)

    with pytest.raises(UnauthorizedError):
        AuthService.verify_user_token(token)


def test_wrong_signature():
    expires_at = datetime.now(UTC) + timedelta(minutes=1)
    payload = {'user_id': 1, 'type': AuthService._USER_TOKEN_TYPE, 'exp': expires_at}
    token = jwt.encode(payload, 'another-secret-for-the-signature-test', algorithm=AuthService._JWT_ALGORITHM)

    with pytest.raises(UnauthorizedError):
        AuthService.verify_user_token(token)


@pytest.mark.integration
@pytest.mark.parametrize('headers', [{}, {'x-refresh-token': 'invalid'}])
def test_invalid_refresh_token(app_client: TestClient, headers):
    response = app_client.post('/refresh_token', headers=headers)
    assert response.status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.integration
@pytest.mark.parametrize('name,password', [('Иванов И.И.', 'qwerty')])
def test_refresh_token(app_client: TestClient, some_user, password: str):
    login = app_client.post('/login', json={'email': some_user['email'], 'password': password})
    refresh_token = login.headers['x-refresh-token']
    app_client.cookies.clear()

    headers = {'x-refresh-token': refresh_token}
    response = app_client.post('/refresh_token', headers=headers)
    assert response.status_code == HTTPStatus.OK
    assert response.cookies['x-user-token'] != login.cookies['x-user-token']
    assert response.headers['x-refresh-token'] != refresh_token
    assert app_client.get('/profile/').json()['id'] == some_user['id']

    repeated = app_client.post('/refresh_token', headers=headers)
    assert repeated.status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.integration
@pytest.mark.parametrize('name,password', [('Иванов И.И.', 'qwerty')])
def test_tokens_are_not_interchangeable(app_client: TestClient, some_user, password: str):
    login = app_client.post('/login', json={'email': some_user['email'], 'password': password})
    user_token = login.cookies['x-user-token']
    refresh_token = login.headers['x-refresh-token']

    profile = app_client.get('/profile/', headers={'Cookie': f'x-user-token={refresh_token}'})
    assert profile.status_code == HTTPStatus.UNAUTHORIZED

    refresh = app_client.post('/refresh_token', headers={'x-refresh-token': user_token})
    assert refresh.status_code == HTTPStatus.UNAUTHORIZED
