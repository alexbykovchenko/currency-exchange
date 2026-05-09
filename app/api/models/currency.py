"""
Pydantic-модели для работы с курсами валют и конвертацией.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class ExchangeRateResponse(BaseModel):
    """
    Схема ответа с актуальными курсами валют.
    """

    base_currency: str = Field(
        ...,
        description="Базовая валюта, относительно которой указаны курсы",
    )
    rates: dict[str, float] = Field(
        ...,
        description="Словарь курсов: код валюты -> курс",
    )
    last_updated: datetime | str = Field(
        ...,
        description="Дата и время последнего обновления курсов",
    )


class CurrencyListResponse(BaseModel):
    """
    Схема ответа со списком доступных валют.
    """

    base_currency: str = Field(
        ...,
        description="Базовая валюта",
    )
    available_currencies: list[str] = Field(
        ...,
        description="Список кодов доступных валют",
    )


class ConversionRequest(BaseModel):
    """
    Схема запроса на конвертацию валюты.
    """

    from_currency: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="Код исходной валюты (например, USD)",
    )
    to_currency: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="Код целевой валюты (например, EUR)",
    )
    amount: float = Field(
        ...,
        gt=0,
        description="Сумма для конвертации (должна быть больше 0)",
    )


class ConversionResponse(BaseModel):
    """
    Схема ответа с результатом конвертации.
    """

    from_currency: str = Field(
        ...,
        description="Код исходной валюты",
    )
    to_currency: str = Field(
        ...,
        description="Код целевой валюты",
    )
    amount: float = Field(
        ...,
        description="Исходная сумма",
    )
    exchange_rate: float = Field(
        ...,
        description="Применённый курс обмена",
    )
    converted_amount: float = Field(
        ...,
        description="Результат конвертации",
    )
