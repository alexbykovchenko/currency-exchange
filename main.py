"""
Точка входа FastAPI-приложения для обмена валют.

Запуск:
    uvicorn main:app --reload
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints import currency, users
from app.core.config import settings

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)

# Создание экземпляра приложения
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Простое приложение для обмена валют. "
        "Позволяет получать актуальные курсы валют "
        "и выполнять конвертацию. "
        "Требуется JWT-аутентификация для доступа к эндпоинтам валют."
    ),
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутеров
app.include_router(users.router)
app.include_router(currency.router)


@app.get("/", tags=["Root"])
async def root():
    """
    Корневой эндпоинт. Возвращает приветственное сообщение
    и ссылку на документацию.
    """
    return {
        "message": f"Добро пожаловать в {settings.APP_NAME}!",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get("/health", tags=["Root"])
async def health_check():
    """
    Проверка работоспособности сервиса.
    """
    return {"status": "ok"}
