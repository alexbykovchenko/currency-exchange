"""
Тесты для Pydantic-моделей приложения.
Проверяет валидацию схем пользователей и валют.
"""

import pytest
from pydantic import ValidationError

from app.api.models.currency import (
    ConversionRequest,
    ConversionResponse,
    CurrencyListResponse,
    ExchangeRateResponse,
)
from app.api.models.user import Token, TokenData, UserCreate, UserLogin, UserResponse


# ============================================================
# Тесты моделей пользователей
# ============================================================


class TestUserCreate:
    """Тесты модели UserCreate."""

    def test_valid_user_create(self):
        user = UserCreate(username="testuser", password="password123")
        assert user.username == "testuser"
        assert user.password == "password123"

    def test_username_too_short(self):
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(username="ab", password="password123")
        assert "String should have at least 3 characters" in str(exc_info.value)

    def test_username_too_long(self):
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(username="a" * 51, password="password123")
        assert "String should have at most 50 characters" in str(exc_info.value)

    def test_password_too_short(self):
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(username="testuser", password="12345")
        assert "String should have at least 6 characters" in str(exc_info.value)

    def test_password_too_long(self):
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(username="testuser", password="a" * 129)
        assert "String should have at most 128 characters" in str(exc_info.value)

    def test_missing_username(self):
        with pytest.raises(ValidationError):
            UserCreate(password="password123")

    def test_missing_password(self):
        with pytest.raises(ValidationError):
            UserCreate(username="testuser")


class TestUserLogin:
    """Тесты модели UserLogin."""

    def test_valid_user_login(self):
        login = UserLogin(username="testuser", password="password123")
        assert login.username == "testuser"
        assert login.password == "password123"

    def test_missing_username(self):
        with pytest.raises(ValidationError):
            UserLogin(password="password123")

    def test_missing_password(self):
        with pytest.raises(ValidationError):
            UserLogin(username="testuser")


class TestUserResponse:
    """Тесты модели UserResponse."""

    def test_valid_user_response(self):
        resp = UserResponse(username="testuser", message="OK")
        assert resp.username == "testuser"
        assert resp.message == "OK"


class TestToken:
    """Тесты модели Token."""

    def test_valid_token(self):
        token = Token(access_token="abc123")
        assert token.access_token == "abc123"
        assert token.token_type == "bearer"

    def test_custom_token_type(self):
        token = Token(access_token="abc123", token_type="custom")
        assert token.token_type == "custom"


class TestTokenData:
    """Тесты модели TokenData."""

    def test_valid_token_data(self):
        data = TokenData(username="testuser")
        assert data.username == "testuser"

    def test_none_username(self):
        data = TokenData()
        assert data.username is None


# ============================================================
# Тесты моделей валют
# ============================================================


class TestConversionRequest:
    """Тесты модели ConversionRequest."""

    def test_valid_conversion_request(self):
        req = ConversionRequest(
            from_currency="USD", to_currency="EUR", amount=100.0
        )
        assert req.from_currency == "USD"
        assert req.to_currency == "EUR"
        assert req.amount == 100.0

    def test_currency_code_too_short(self):
        with pytest.raises(ValidationError) as exc_info:
            ConversionRequest(from_currency="US", to_currency="EUR", amount=100.0)
        assert "String should have at least 3 characters" in str(exc_info.value)

    def test_currency_code_too_long(self):
        with pytest.raises(ValidationError) as exc_info:
            ConversionRequest(from_currency="USDD", to_currency="EUR", amount=100.0)
        assert "String should have at most 3 characters" in str(exc_info.value)

    def test_negative_amount(self):
        with pytest.raises(ValidationError) as exc_info:
            ConversionRequest(
                from_currency="USD", to_currency="EUR", amount=-10.0
            )
        assert "greater than 0" in str(exc_info.value)

    def test_zero_amount(self):
        with pytest.raises(ValidationError) as exc_info:
            ConversionRequest(from_currency="USD", to_currency="EUR", amount=0)
        assert "greater than 0" in str(exc_info.value)

    def test_missing_fields(self):
        with pytest.raises(ValidationError):
            ConversionRequest()


class TestConversionResponse:
    """Тесты модели ConversionResponse."""

    def test_valid_conversion_response(self):
        resp = ConversionResponse(
            from_currency="USD",
            to_currency="EUR",
            amount=100.0,
            exchange_rate=0.85,
            converted_amount=85.0,
        )
        assert resp.from_currency == "USD"
        assert resp.to_currency == "EUR"
        assert resp.amount == 100.0
        assert resp.exchange_rate == 0.85
        assert resp.converted_amount == 85.0


class TestExchangeRateResponse:
    """Тесты модели ExchangeRateResponse."""

    def test_valid_exchange_rate_response(self):
        resp = ExchangeRateResponse(
            base_currency="USD",
            rates={"EUR": 0.85, "GBP": 0.73},
            last_updated="2024-01-01",
        )
        assert resp.base_currency == "USD"
        assert "EUR" in resp.rates
        assert resp.rates["EUR"] == 0.85


class TestCurrencyListResponse:
    """Тесты модели CurrencyListResponse."""

    def test_valid_currency_list_response(self):
        resp = CurrencyListResponse(
            base_currency="USD",
            available_currencies=["EUR", "GBP", "USD"],
        )
        assert resp.base_currency == "USD"
        assert len(resp.available_currencies) == 3
