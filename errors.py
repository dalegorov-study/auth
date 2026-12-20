class UnauthorizedError(Exception):
    ...


class RefreshTokenNotFoundError(Exception):
    ...


class UserNotFoundError(Exception):
    ...


class UserEmailAlreadyExistsError(Exception):
    ...


class UserProfileNotFoundError(Exception):
    ...


class UserInactiveError(Exception):
    ...


class FileAlreadyExistsError(Exception):
    ...


class InvalidFileDataError(Exception):
    ...


class TemporaryMailError(Exception):
    """Временный сбой почтового сервера: такую ошибку имеет смысл повторить."""


class InvalidRecipientError(Exception):
    """Письмо доставить нельзя: повторы не помогут, событие уходит в DLQ."""
