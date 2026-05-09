"""
Модуль безопасности: создание и проверка JWT-токенов,
хеширование и проверка паролей.
"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    """
    Хеширует пароль с использованием bcrypt.

    Аргументы:
        password: Открытый пароль.

    Возвращает:
        Строку с хешем пароля.
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Проверяет, соответствует ли открытый пароль хешу.

    Аргументы:
        plain_password: Открытый пароль для проверки.
        hashed_password: Хеш пароля для сравнения.

    Возвращает:
        True, если пароль соответствует хешу, иначе False.
    """
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """
    Создаёт JWT access-токен.

    Аргументы:
        data: Словарь с полезной нагрузкой (обычно {"sub": username}).
        expires_delta: Время жизни токена. Если не указано,
                       используется значение из настроек.

    Возвращает:
        Закодированный JWT-токен в виде строки.
    """
    to_encode = data.copy()

    if expires_delta is not None:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        )

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def decode_access_token(token: str) -> dict | None:
    """
    Декодирует и проверяет JWT-токен.

    Аргументы:
        token: JWT-токен в виде строки.

    Возвращает:
        Словарь с полезной нагрузкой, если токен валиден,
        или None, если токен недействителен / истёк.
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
