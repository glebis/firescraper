# Firescraper Backend API

FastAPI backend для управления новостями и постами.

## Установка

```bash
pip install -r ../requirements.txt
```

## Запуск

Из корня проекта:
```bash
./run_backend.sh
```

Или напрямую:
```bash
cd backend
uvicorn main:app --reload --port 8000
```

API доступен на: http://localhost:8000
Документация: http://localhost:8000/docs

## API Endpoints

### News
- `GET /api/news/dates` - список дат с новостями
- `GET /api/news/{date}` - новости за дату
- `PUT /api/news/{date}` - обновить новости
- `DELETE /api/news/{date}` - удалить новость по URL

### Posts
- `GET /api/posts/{type}/dates` - список дат с постами (long/short)
- `GET /api/posts/{type}/{date}` - посты за дату
- `PUT /api/posts/{type}/{date}` - обновить посты
- `DELETE /api/posts/{type}/{date}` - удалить пост по теме

### Scraper
- `GET /api/scraper/status` - статус скрейпера
- `POST /api/scraper/start` - запустить скрейпинг
- `POST /api/scraper/stop` - остановить скрейпинг
- `WS /api/scraper/ws` - WebSocket для real-time обновлений

## WebSocket Example

```javascript
const ws = new WebSocket('ws://localhost:8000/api/scraper/ws');
ws.onmessage = (event) => {
  const status = JSON.parse(event.data);
  console.log(status.message, status.progress);
};
```

## Структура данных

### NewsItem
```json
{
  "title": "Заголовок",
  "source": "techcrunch.com",
  "url": "https://...",
  "published_at": "2024-11-06 10:30:00 UTC",
  "relevance": 0.95,
  "summary": "Краткое описание",
  "content": "Полный текст",
  "facts": ["факт 1", "факт 2"],
  "theme": "ИИ-агенты"
}
```

### Post
```json
{
  "theme": "ИИ-агенты",
  "content": "Текст поста...",
  "hashtags": ["#AI", "#tech"],
  "date": "2024-11-06"
}
```
