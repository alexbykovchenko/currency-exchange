"""
Модуль для работы с внешним API обменных курсов.

Использует бесплатный API open.er-api.com, который не требует
регистрации и API-ключа для базового использования.
При необходимости можно переключиться на другой провайдер,
изменив EXCHANGE_API_URL в настройках.
"""

import logging
from datetime import datetime, timezone

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# Кэш курсов валют для уменьшения количества запросов к внешнему API
_rates_cache: dict[str, dict] = {}
_cache_timestamp: dict[str, datetime] = {}
CACHE_TTL_SECONDS: int = 3600  # Время жизни кэша: 1 час


async def fetch_exchange_rates(base_currency: str = "USD") -> dict:
    """
    Получает курсы валют из внешнего API.

    Используется бесплатное API open.er-api.com, которое возвращает
    актуальные курсы относительно указанной базовой валюты.

    Формат ответа API:
    {
        "result": "success",
        "provider": "...",
        "documentation": "...",
        "terms_of_use": "...",
        "time_last_update_unix": 1234567890,
        "time_last_update_utc": "...",
        "time_next_update_unix": 1234567890,
        "time_next_update_utc": "...",
        "time_eol_unix": 0,
        "base_code": "USD",
        "rates": {
            "USD": 1,
            "EUR": 0.85,
            ...
        }
    }

    Аргументы:
        base_currency: Код базовой валюты (по умолчанию USD).

    Возвращает:
        Словарь с ключами "base_code", "rates", "time_last_update_utc".

    Выбрасывает:
        httpx.HTTPStatusError: При ошибке HTTP-запроса.
        httpx.RequestError: При ошибке соединения.
    """
    global _rates_cache, _cache_timestamp

    # Проверяем кэш
    now = datetime.now(timezone.utc)
    if base_currency in _rates_cache and base_currency in _cache_timestamp:
        elapsed = (now - _cache_timestamp[base_currency]).total_seconds()
        if elapsed < CACHE_TTL_SECONDS:
            logger.info(
                f"Возврат курсов {base_currency} из кэша "
                f"(возраст кэша: {elapsed:.0f} сек.)"
            )
            return _rates_cache[base_currency]

    # Формируем URL запроса
    url = f"{settings.EXCHANGE_API_URL}/{base_currency}"

    # Подготавливаем заголовки (если нужен API-ключ)
    headers = {}
    if settings.EXCHANGE_API_KEY:
        headers["apikey"] = settings.EXCHANGE_API_KEY

    logger.info(f"Запрос курсов валют с {url}")

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()

    data = response.json()

    # Проверяем успешность ответа
    if data.get("result") != "success":
        logger.error(f"Внешний API вернул ошибку: {data}")
        raise ValueError(
            f"Внешний API вернул ошибку: {data.get('error-type', 'unknown')}"
        )

    # Сохраняем в кэш
    _rates_cache[base_currency] = data
    _cache_timestamp[base_currency] = now

    logger.info(
        f"Получены курсы для {base_currency}: "
        f"{len(data.get('rates', {}))} валют"
    )

    return data


async def get_rate(from_currency: str, to_currency: str) -> float:
    """
    Получает курс обмена между двумя валютами.

    Сначала получает все курсы относительно базовой валюты (USD),
    затем вычисляет кросс-курс.

    Аргументы:
        from_currency: Исходная валюта.
        to_currency: Целевая валюта.

    Возвращает:
        Курс обмена: сколько единиц to_currency
        соответствует 1 единице from_currency.

    Выбрасывает:
        ValueError: Если код валюты не найден.
    """
    # Получаем курсы относительно USD (базовая валюта API)
    data = await fetch_exchange_rates("USD")
    rates = data.get("rates", {})

    from_currency = from_currency.upper()
    to_currency = to_currency.upper()

    if from_currency not in rates:
        raise ValueError(
            f"Валюта {from_currency} не найдена. "
            f"Доступные валюты: {list(rates.keys())}"
        )
    if to_currency not in rates:
        raise ValueError(
            f"Валюта {to_currency} не найдена. "
            f"Доступные валюты: {list(rates.keys())}"
        )

    # Кросс-курс: (курс to_currency / курс from_currency)
    rate = rates[to_currency] / rates[from_currency]
    return rate


async def get_available_currencies(base_currency: str = "USD") -> list[str]:
    """
    Получает список всех доступных валют.

    Аргументы:
        base_currency: Базовая валюта для запроса.

    Возвращает:
        Отсортированный список кодов доступных валют.
    """
    data = await fetch_exchange_rates(base_currency)
    rates = data.get("rates", {})
    return sorted(rates.keys())


def clear_cache() -> None:
    """Очищает кэш курсов валют. Полезно для тестирования."""
    global _rates_cache, _cache_timestamp
    _rates_cache = {}
    _cache_timestamp = {}
