"""
Конфигурация приложения.
Загружает настройки из переменных окружения и .env файла.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Класс настроек приложения.
    Все значения загружаются из переменных окружения / .env файла.
    """

    # --- Настройки приложения ---
    APP_NAME: str = "Currency Exchange API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # --- Настройки JWT ---
    JWT_SECRET_KEY: str = "super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- Настройки внешнего API курсов валют ---
    EXCHANGE_API_URL: str = "https://open.er-api.com/v6/latest"
    EXCHANGE_API_KEY: str = ""  # Для API, требующих ключ (необязательно)

    # --- Настройки базы данных (in-memory для простоты) ---
    # В реальном проекте здесь была бы строка подключения к БД

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


settings = Settings()
