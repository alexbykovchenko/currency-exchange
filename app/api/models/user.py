"""
Pydantic-модели для пользователей и аутентификации.
"""

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    """
    Схема для регистрации нового пользователя.
    """

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Имя пользователя (от 3 до 50 символов)",
    )
    password: str = Field(
        ...,
        min_length=6,
        max_length=128,
        description="Пароль (от 6 до 128 символов)",
    )


class UserLogin(BaseModel):
    """
    Схема для входа пользователя.
    """

    username: str = Field(
        ...,
        description="Имя пользователя",
    )
    password: str = Field(
        ...,
        description="Пароль",
    )


class UserResponse(BaseModel):
    """
    Схема ответа с информацией о пользователе.
    """

    username: str
    message: str


class Token(BaseModel):
    """
    Схема JWT-токена.
    """

    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """
    Схема данных, извлекаемых из JWT-токена.
    """

    username: str | None = None
