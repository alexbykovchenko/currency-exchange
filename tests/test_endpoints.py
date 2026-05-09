"""
Тесты для эндпоинтов API.
Использует TestClient FastAPI с мокированием внешнего API.
"""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token, hash_password
from app.utils.external_api import clear_cache

# Импортируем приложение после настройки переменных окружения
from main import app

client = TestClient(app)


# ============================================================
# Фикстуры
# ============================================================


@pytest.fixture(autouse=True)
def _clear_external_api_cache():
    """Очищает кэш внешнего API перед каждым тестом."""
    clear_cache()
    yield
    clear_cache()


@pytest.fixture
def register_user():
    """Регистрирует тестового пользователя и возвращает его данные."""
    response = client.post(
        "/users/register",
        json={"username": "testuser", "password": "password123"},
    )
    return response


@pytest.fixture
def auth_token(register_user):
    """Возвращает JWT-токен для тестового пользователя."""
    response = client.post(
        "/users/login",
        data={"username": "testuser", "password": "password123"},
    )
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(auth_token):
    """Возвращает заголовки авторизации с Bearer-токеном."""
    return {"Authorization": f"Bearer {auth_token}"}


# Мок-данные внешнего API
MOCK_RATES_DATA = {
    "result": "success",
    "base_code": "USD",
    "time_last_update_utc": "Fri, 01 Jan 2024 00:00:00 +0000",
    "rates": {
        "USD": 1.0,
        "EUR": 0.85,
        "GBP": 0.73,
        "RUB": 90.5,
        "CNY": 7.2,
        "JPY": 149.5,
    },
}


# ============================================================
# Тесты корневых эндпоинтов
# ============================================================


class TestRootEndpoints:
    """Тесты корневых эндпоинтов приложения."""

    def test_root(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data

    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


# ============================================================
# Тесты эндпоинтов пользователей
# ============================================================


class TestUserRegistration:
    """Тесты регистрации пользователей."""

    def test_register_success(self, register_user):
        assert register_user.status_code == 201
        data = register_user.json()
        assert data["username"] == "testuser"
        assert "сохран" in data["message"].lower() or "регистр" in data["message"].lower()

    def test_register_duplicate_user(self, register_user):
        """Повторная регистрация с тем же именем должна вернуть 409."""
        response = client.post(
            "/users/register",
            json={"username": "testuser", "password": "password123"},
        )
        assert response.status_code == 409

    def test_register_short_username(self):
        response = client.post(
            "/users/register",
            json={"username": "ab", "password": "password123"},
        )
        assert response.status_code == 422

    def test_register_short_password(self):
        response = client.post(
            "/users/register",
            json={"username": "testuser2", "password": "12345"},
        )
        assert response.status_code == 422


class TestUserLogin:
    """Тесты входа пользователей."""

    def test_login_success(self, register_user):
        response = client.post(
            "/users/login",
            data={"username": "testuser", "password": "password123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, register_user):
        response = client.post(
            "/users/login",
            data={"username": "testuser", "password": "wrongpassword"},
        )
        assert response.status_code == 401

    def test_login_nonexistent_user(self):
        response = client.post(
            "/users/login",
            data={"username": "nonexistent", "password": "password123"},
        )
        assert response.status_code == 401


class TestUserInfo:
    """Тесты получения информации о текущем пользователе."""

    def test_get_current_user(self, auth_headers):
        response = client.get(
            "/users/me",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"

    def test_get_current_user_invalid_token(self):
        response = client.get(
            "/users/me",
            headers={"Authorization": "Bearer invalid-token"},
        )
        assert response.status_code == 401


# ============================================================
# Тесты эндпоинтов валют (с мокированием внешнего API)
# ============================================================


class TestExchangeRates:
    """Тесты получения курсов валют."""

    @patch("app.api.endpoints.currency.fetch_exchange_rates", new_callable=AsyncMock)
    def test_get_rates_success(self, mock_fetch, auth_headers):
        mock_fetch.return_value = MOCK_RATES_DATA

        response = client.get(
            "/currency/rates",
            headers=auth_headers,
            params={"base_currency": "USD"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["base_currency"] == "USD"
        assert "rates" in data
        assert "EUR" in data["rates"]

    def test_get_rates_unauthorized(self):
        """Доступ без токена должен вернуть 401."""
        response = client.get("/currency/rates")
        assert response.status_code == 401

    @patch("app.api.endpoints.currency.fetch_exchange_rates", new_callable=AsyncMock)
    def test_get_rates_api_error(self, mock_fetch, auth_headers):
        mock_fetch.side_effect = Exception("API unavailable")

        response = client.get(
            "/currency/rates",
            headers=auth_headers,
            params={"base_currency": "USD"},
        )
        assert response.status_code == 503


class TestCurrencyList:
    """Тесты списка доступных валют."""

    @patch("app.api.endpoints.currency.fetch_exchange_rates", new_callable=AsyncMock)
    def test_list_currencies_success(self, mock_fetch, auth_headers):
        mock_fetch.return_value = MOCK_RATES_DATA

        response = client.get(
            "/currency/currencies",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["base_currency"] == "USD"
        assert "available_currencies" in data
        assert len(data["available_currencies"]) > 0

    def test_list_currencies_unauthorized(self):
        response = client.get("/currency/currencies")
        assert response.status_code == 401


class TestCurrencyConversion:
    """Тесты конвертации валют."""

    @patch("app.api.endpoints.currency.get_rate", new_callable=AsyncMock)
    def test_convert_success(self, mock_get_rate, auth_headers):
        mock_get_rate.return_value = 0.85

        response = client.post(
            "/currency/convert",
            headers=auth_headers,
            json={
                "from_currency": "USD",
                "to_currency": "EUR",
                "amount": 100.0,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["from_currency"] == "USD"
        assert data["to_currency"] == "EUR"
        assert data["amount"] == 100.0
        assert data["exchange_rate"] == 0.85
        assert data["converted_amount"] == 85.0

    @patch("app.api.endpoints.currency.get_rate", new_callable=AsyncMock)
    def test_convert_rub_to_eur(self, mock_get_rate, auth_headers):
        """Тест кросс-курса: RUB -> EUR."""
        expected_rate = 0.85 / 90.5  # Кросс-курс EUR/RUB
        mock_get_rate.return_value = expected_rate

        response = client.post(
            "/currency/convert",
            headers=auth_headers,
            json={
                "from_currency": "RUB",
                "to_currency": "EUR",
                "amount": 1000.0,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["from_currency"] == "RUB"
        assert data["to_currency"] == "EUR"
        assert abs(data["exchange_rate"] - round(expected_rate, 6)) < 0.0001

    def test_convert_unauthorized(self):
        response = client.post(
            "/currency/convert",
            json={
                "from_currency": "USD",
                "to_currency": "EUR",
                "amount": 100.0,
            },
        )
        assert response.status_code == 401

    @patch("app.api.endpoints.currency.get_rate", new_callable=AsyncMock)
    def test_convert_invalid_currency(self, mock_get_rate, auth_headers):
        mock_get_rate.side_effect = ValueError("Валюта XYZ не найдена.")

        response = client.post(
            "/currency/convert",
            headers=auth_headers,
            json={
                "from_currency": "XYZ",
                "to_currency": "EUR",
                "amount": 100.0,
            },
        )
        assert response.status_code == 400

    def test_convert_negative_amount(self, auth_headers):
        """Отрицательная сумма должна вызывать ошибку валидации."""
        response = client.post(
            "/currency/convert",
            headers=auth_headers,
            json={
                "from_currency": "USD",
                "to_currency": "EUR",
                "amount": -100.0,
            },
        )
        assert response.status_code == 422


# ============================================================
# Тесты модуля безопасности
# ============================================================


class TestSecurity:
    """Тесты функций безопасности."""

    def test_hash_and_verify_password(self):
        from app.core.security import hash_password, verify_password

        hashed = hash_password("mypassword")
        assert verify_password("mypassword", hashed) is True
        assert verify_password("wrongpassword", hashed) is False

    def test_create_and_decode_token(self):
        from app.core.security import create_access_token, decode_access_token

        token = create_access_token(data={"sub": "testuser"})
        payload = decode_access_token(token)
        assert payload is not None
        assert payload["sub"] == "testuser"

    def test_decode_invalid_token(self):
        from app.core.security import decode_access_token

        payload = decode_access_token("invalid-token")
        assert payload is None

    def test_expired_token(self):
        """Токен с нулевым сроком действия должен быть недействителен."""
        from datetime import timedelta

        from app.core.security import create_access_token, decode_access_token

        token = create_access_token(
            data={"sub": "testuser"},
            expires_delta=timedelta(seconds=-1),
        )
        # Токен уже истёк
        payload = decode_access_token(token)
        assert payload is None
