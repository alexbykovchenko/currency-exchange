"""
Эндпоинты для регистрации и аутентификации пользователей.
Включает регистрацию, вход и получение информации о текущем пользователе.
"""

import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

from app.api.models.user import (
    Token,
    TokenData,
    UserCreate,
    UserLogin,
    UserResponse,
)
from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])

# Схема OAuth2 для /users/me
oauth2_scheme_users = OAuth2PasswordBearer(tokenUrl="/users/login")

# --- In-memory хранилище пользователей ---
# Ключ: username, Значение: {"username": str, "hashed_password": str}
_users_db: dict[str, dict] = {}


def get_users_db() -> dict[str, dict]:
    """Возвращает ссылку на in-memory базу пользователей (для тестов)."""
    return _users_db


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация нового пользователя",
    description="Создаёт нового пользователя с указанным именем и паролем.",
)
async def register(user_data: UserCreate):
    """
    Регистрирует нового пользователя.

    Проверяет, что имя пользователя не занято, хеширует пароль
    и сохраняет пользователя в in-memory хранилище.
    """
    if user_data.username in _users_db:
        logger.warning(f"Попытка регистрации с занятым именем: {user_data.username}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Пользователь '{user_data.username}' уже существует.",
        )

    hashed_pw = hash_password(user_data.password)
    _users_db[user_data.username] = {
        "username": user_data.username,
        "hashed_password": hashed_pw,
    }

    logger.info(f"Зарегистрирован новый пользователь: {user_data.username}")

    return UserResponse(
        username=user_data.username,
        message="Пользователь успешно зарегистрирован.",
    )


@router.post(
    "/login",
    response_model=Token,
    summary="Вход пользователя",
    description="Аутентифицирует пользователя и возвращает JWT-токен.",
)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Аутентифицирует пользователя и выдаёт JWT-токен.

    Использует стандартную форму OAuth2 (username + password).
    Возвращает access_token, который нужно передавать
    в заголовке Authorization: Bearer <token>.
    """
    user = _users_db.get(form_data.username)

    if user is None or not verify_password(form_data.password, user["hashed_password"]):
        logger.warning(
            f"Неудачная попытка входа для пользователя: {form_data.username}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": form_data.username},
        expires_delta=timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    logger.info(f"Успешный вход пользователя: {form_data.username}")

    return Token(access_token=access_token, token_type="bearer")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Информация о текущем пользователе",
    description="Возвращает имя текущего аутентифицированного пользователя.",
)
async def get_current_user(token: str = Depends(oauth2_scheme_users)):
    """
    Возвращает информацию о текущем пользователе по JWT-токену.

    Декодирует токен и извлекает имя пользователя из поля 'sub'.
    """
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный или истёкший токен.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username = payload.get("sub")
    token_data = TokenData(username=username)

    if token_data.username not in _users_db:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return UserResponse(
        username=token_data.username,
        message="Аутентификация успешна.",
    )
