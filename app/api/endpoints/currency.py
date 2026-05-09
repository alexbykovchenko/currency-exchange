"""
Эндпоинты для работы с курсами валют и конвертацией.
Доступны только аутентифицированным пользователям (JWT).
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.api.models.currency import (
    ConversionRequest,
    ConversionResponse,
    CurrencyListResponse,
    ExchangeRateResponse,
)
from app.api.models.user import TokenData
from app.core.security import decode_access_token
from app.utils.external_api import (
    fetch_exchange_rates,
    get_available_currencies,
    get_rate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/currency", tags=["Currency"])

# Схема OAuth2 для извлечения токена из заголовка Authorization
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> TokenData:
    """
    Зависимость (dependency) для проверки JWT-токена.

    Извлекает токен из заголовка Authorization,
    декодирует его и возвращает данные пользователя.

    Выбрасывает HTTPException 401, если токен недействителен.
    """
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный или истёкший токен. Выполните вход повторно.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username: str | None = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Некорректный токен: отсутствует имя пользователя.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenData(username=username)


@router.get(
    "/rates",
    response_model=ExchangeRateResponse,
    summary="Получить актуальные курсы валют",
    description="Возвращает последние курсы валют относительно указанной базовой валюты.",
)
async def get_exchange_rates(
    base_currency: str = "USD",
    current_user: TokenData = Depends(get_current_user),
):
    """
    Возвращает актуальные курсы валют.

    Позволяет указать базовую валюту через query-параметр
    (по умолчанию USD). Требует аутентификации.
    """
    logger.info(
        f"Запрос курсов валют: base={base_currency}, "
        f"пользователь={current_user.username}"
    )

    try:
        data = await fetch_exchange_rates(base_currency.upper())
    except Exception as exc:
        logger.error(f"Ошибка при получении курсов: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Не удалось получить курсы валют от внешнего API: {str(exc)}",
        )

    return ExchangeRateResponse(
        base_currency=data.get("base_code", base_currency.upper()),
        rates=data.get("rates", {}),
        last_updated=data.get("time_last_update_utc", datetime.now(timezone.utc)),
    )


@router.get(
    "/currencies",
    response_model=CurrencyListResponse,
    summary="Список доступных валют",
    description="Возвращает список кодов всех доступных валют.",
)
async def list_currencies(
    base_currency: str = "USD",
    current_user: TokenData = Depends(get_current_user),
):
    """
    Возвращает список всех доступных валютных кодов.

    Полезно для проверки доступности конкретной валюты
    перед выполнением конвертации.
    """
    logger.info(
        f"Запрос списка валют: base={base_currency}, "
        f"пользователь={current_user.username}"
    )

    try:
        currencies = await get_available_currencies(base_currency.upper())
    except Exception as exc:
        logger.error(f"Ошибка при получении списка валют: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Не удалось получить список валют: {str(exc)}",
        )

    return CurrencyListResponse(
        base_currency=base_currency.upper(),
        available_currencies=currencies,
    )


@router.post(
    "/convert",
    response_model=ConversionResponse,
    summary="Конвертировать валюту",
    description="Выполняет конвертацию указанной суммы из одной валюты в другую.",
)
async def convert_currency(
    conversion: ConversionRequest,
    current_user: TokenData = Depends(get_current_user),
):
    """
    Выполняет конвертацию валюты.

    Принимает исходную валюту, целевую валюту и сумму.
    Возвращает результат конвертации с указанием
    применённого курса обмена.

    Требует аутентификации.
    """
    logger.info(
        f"Запрос конвертации: {conversion.amount} "
        f"{conversion.from_currency} -> {conversion.to_currency}, "
        f"пользователь={current_user.username}"
    )

    try:
        rate = await get_rate(
            conversion.from_currency.upper(),
            conversion.to_currency.upper(),
        )
    except ValueError as exc:
        logger.warning(f"Ошибка валидации валюты: {exc}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except Exception as exc:
        logger.error(f"Ошибка при конвертации: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Не удалось выполнить конвертацию: {str(exc)}",
        )

    converted_amount = round(conversion.amount * rate, 6)

    return ConversionResponse(
        from_currency=conversion.from_currency.upper(),
        to_currency=conversion.to_currency.upper(),
        amount=conversion.amount,
        exchange_rate=round(rate, 6),
        converted_amount=converted_amount,
    )
