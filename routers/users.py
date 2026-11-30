from fastapi import APIRouter, BackgroundTasks, HTTPException, status, Response
from typing import Sequence
from pydantic import BaseModel
from models.users import UserModel
from dependencies import (
    UserServiceDepend,
    UserManagementServiceDepend,
    CurrentUserDepend,
)
from errors import UserNotFoundError, UserEmailAlreadyExistsError
from clients.analytics import track_registration


class CreateUserInDto(BaseModel):
    name: str
    password: str
    email: str


class LoginUserInDto(BaseModel):
    email: str
    password: str


router = APIRouter()
root_router = APIRouter()


@router.get('/', status_code=status.HTTP_200_OK)
async def get_many(user_service: UserServiceDepend) -> Sequence[UserModel]:
    return await user_service.get_many()


@router.post('/', status_code=status.HTTP_201_CREATED)
async def register(
    data: CreateUserInDto,
    user_service: UserServiceDepend,
    background_tasks: BackgroundTasks,
) -> UserModel:
    try:
        user = await user_service.register(dict(data))
    except UserEmailAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Пользователь с таким email уже существует',
        )

    # TODO (семинар 5, задание 2): сейчас клиент ждёт аналитику ANALYTICS_DELAY_S секунд.
    # Перенесите вызов в фон через background_tasks, чтобы ручка отвечала сразу.
    await track_registration(user.id, user.email)

    return user


@router.get('/{user_id}')
async def get(user_id: int, user_service: UserServiceDepend) -> UserModel:
    try:
        return await user_service.get(user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Пользователь {user_id} не найден',
        )


@router.patch('/deactivate/{user_id}')
async def deactivate(
    user_id: int,
    current_user: CurrentUserDepend,
    user_service: UserServiceDepend,
) -> UserModel:
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Можно изменять только своего пользователя',
        )

    try:
        return await user_service.deactivate(user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Пользователь {user_id} не найден',
        )


@router.delete('/{user_id}')
async def delete(
    user_id: int,
    current_user: CurrentUserDepend,
    user_management_service: UserManagementServiceDepend,
) -> UserModel:
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Можно удалять только своего пользователя',
        )

    try:
        return await user_management_service.delete(current_user)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Пользователь {user_id} не найден',
        )


@root_router.post('/login')
async def login(
    dto: LoginUserInDto,
    response: Response,
    user_service: UserServiceDepend,
) -> UserModel:
    try:
        user = await user_service.login(dto.email, dto.password)

        response.set_cookie(
            key="x-user-id",
            value=str(user.id),
        )

        return user
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Логин или пароль не верны',
        )
