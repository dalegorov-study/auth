from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from errors import UserNotFoundError
from models.users import UserModel
from services.auth import AuthService
from services.users import UserService
from services.user_management import UserManagementService


def user_service() -> UserService:
    return UserService()


UserServiceDepend = Annotated[UserService, Depends(user_service)]


def auth_service(user_service: UserServiceDepend) -> AuthService:
    return AuthService(user_service=user_service)


AuthServiceDepend = Annotated[AuthService, Depends(auth_service)]


def user_management_service(user_service: UserServiceDepend) -> UserManagementService:
    return UserManagementService(user_service=user_service)


UserManagementServiceDepend = Annotated[UserManagementService, Depends(user_management_service)]


async def get_current_user(request: Request, user_service: UserServiceDepend) -> UserModel:
    user_id = request.state.user_id

    try:
        return await user_service.get(user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Пользователь {user_id} не найден',
        )


CurrentUserDepend = Annotated[UserModel, Depends(get_current_user)]
