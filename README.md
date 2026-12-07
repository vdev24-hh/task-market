# Task Market

Веб-сервис для поиска работы и исполнителей.

[Live-demo](http://aiground.space:8000)

## Требования

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL

## Установка

```bash
git clone https://github.com/vdev24-hh/task-market.git
cd task-market
```

Создайте базу данных и пользователя в PostgreSQL.

Создайте `.env` на основе `.env.example` и укажите необходимые значения.

## Запуск

```bash
uv run uvicorn src.main:app
```

## Использование

Откройте http://127.0.0.1:8000
