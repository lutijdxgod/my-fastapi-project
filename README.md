# my-fastapi-project

Два микросервиса на FastAPI с хранением в SQLite: **todo_app** — CRUD задач, **shorturl_app** — сокращение ссылок. Swagger-документация каждого сервиса — `/docs`.

## Эндпоинты

- **todo_app**: `POST /items`, `GET /items`, `GET /items/{id}`, `PUT /items/{id}`, `DELETE /items/{id}`
- **shorturl_app**: `POST /shorten` (тело `{"url": "..."}`), `GET /{short_id}` — редирект, `GET /stats/{short_id}` — статистика

## Локальный запуск

```bash
cd todo_app
pip install -r requirements.txt
uvicorn main:app --port 8000
```

Для shorturl_app то же самое, порт 8001.

## Docker

```bash
docker build -t <логин>/todo-service:latest todo_app/
docker build -t <логин>/shorturl-service:latest shorturl_app/

docker run -d -p 8000:80 -v todo_data:/app/data <логин>/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data <логин>/shorturl-service:latest
```

База SQLite лежит в `/app/data` (именованный том), данные сохраняются между перезапусками контейнера.
