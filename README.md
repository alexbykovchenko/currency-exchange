# Currency Exchange API

FastAPI-приложение для обмена валют с JWT-аутентификацией.

## Возможности

- Регистрация и аутентификация пользователей (JWT)
- Получение актуальных курсов валют
- Конвертация валют в реальном времени
- Список доступных валют
- Кэширование ответов внешнего API

## Структура проекта

```
project/
│
├── app/
│   ├── api/
│   │   ├── endpoints/
│   │   │   ├── currency.py    — Эндпоинты курсов и конвертации
│   │   │   └── users.py       — Эндпоинты регистрации и входа
│   │   └── models/
│   │       ├── currency.py    — Pydantic-модели валют
│   │       └── user.py        — Pydantic-модели пользователей
│   ├── core/
│   │   ├── config.py          — Настройки приложения
│   │   └── security.py        — JWT и хеширование паролей
│   └── utils/
│       └── external_api.py    — Работа с внешним API курсов
├── tests/
│   ├── test_endpoints.py
│   └── test_models.py
├── .env
├── .gitignore
├── main.py
├── pyproject.toml
└── requirements.txt
```

| Метод | Путь | Описание | Авторизация |
|-------|------|----------|-------------|
| `POST` | `/users/register` | Регистрация | Нет |
| `POST` | `/users/login` | Вход (JWT-токен) | Нет |
| `GET` | `/users/me` | Профиль пользователя | JWT |
| `GET` | `/currency/rates` | Актуальные курсы валют | JWT |
| `GET` | `/currency/currencies` | Список доступных валют | JWT |
| `POST` | `/currency/convert` | Конвертация валют | JWT |


Ключевые решения
Внешний API: используется бесплатный open.er-api.com (без ключа), легко переключается на APILayer через .env
Кэширование: курсы кэшируются на 1 час для экономии запросов к API
Безопасность: bcrypt для паролей, PyJWT для токенов
Кросс-курсы: конвертация любых пар валют через расчёт относительно базовой (USD)
Зап

## Быстрый старт

### 1. Установка зависимостей

```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
```

### 2. Настройка окружения

Скопируйте `.env` и при необходимости измените значения:

```bash
cp .env .env
```

Обязательно замените `JWT_SECRET_KEY` на надёжный ключ в продакшене!

### 3. Запуск сервера

```bash
uvicorn main:app --reload --reload-exclude ".venv12"
```

Сервер запустится на http://localhost:8000

### 4. Документация

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Использование API

### Регистрация

```bash
curl -X POST http://localhost:8000/users/register \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "password": "mypassword123"}'
```

### Вход (получение токена)

```bash
curl -X POST http://localhost:8000/users/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=testuser&password=mypassword123"
```

### Получение курсов валют

```bash
curl -X GET "http://localhost:8000/currency/rates?base_currency=USD" \
  -H "Authorization: Bearer <your_token>"
```

### Конвертация валют

```bash
curl -X POST http://localhost:8000/currency/convert \
  -H "Authorization: Bearer <your_token>" \
  -H "Content-Type: application/json" \
  -d '{"from_currency": "USD", "to_currency": "EUR", "amount": 100}'
```

### Список доступных валют

```bash
curl -X GET "http://localhost:8000/currency/currencies" \
  -H "Authorization: Bearer <your_token>"
```

## Внешний API

По умолчанию используется бесплатный API [open.er-api.com](https://open.er-api.com/),
не требующий регистрации и API-ключа.

При необходимости можно переключиться на другой провайдер,
изменив `EXCHANGE_API_URL` и `EXCHANGE_API_KEY` в файле `.env`.


https://github.com/alexbykovchenko/currency-exchange

## Тестирование

```bash
pytest
```
