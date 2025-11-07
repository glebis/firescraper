# Firescraper - Технический план реализации

## Обзор проекта

Автоматический агент для мониторинга новостей по заданным темам с использованием Firecrawl. Агент собирает новости, дедупликирует их (3-уровневая система), анализирует через Claude API и генерирует посты для разных платформ социальных сетей.

**Основной цикл:** каждые 24 часа через cron

**Тестовая тема:** Новые ИИ-агенты

---

## Архитектура системы

```
┌─────────────────────────────────────────────────────────┐
│ 1. CONFIG LOADER                                        │
│    - Загрузить topics.md                                │
│    - Загрузить .env (API ключи, источники)              │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 2. SCRAPER (Firecrawl)                                  │
│    - Для каждой темы выполнить поиск                    │
│    - Собрать новости за последние 24 часа               │
│    - Сохранить: URL, title, content, source, date       │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 3. DEDUPLICATOR (3-уровневая система)                   │
│    Уровень 1: URL-хэши (Set lookup)                     │
│    Уровень 2: Levenshtein distance заголовков (>85%)    │
│    Уровень 3: Claude извлекает факты → сравнение       │
│    ↓                                                     │
│    Выход: список уникальных новостей                    │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 4. ANALYZER (Claude API)                                │
│    - Извлечение ключевых фактов из новостей            │
│    - Анализ релевантности к теме                        │
│    - Подготовка материала для постов                    │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 5. POST GENERATOR (Claude API)                          │
│    - Генерация постов для LinkedIn/FB/VK (длинные)      │
│    - Генерация постов для X/Threads (короткие)          │
│    - Сохранение в Markdown                              │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 6. STORAGE                                              │
│    - Сохранить новости в data/news/YYYY-MM-DD.md        │
│    - Сохранить посты в data/posts/long/ и short/        │
│    - Обновить cache/ для дедупликации                   │
└─────────────────────────────────────────────────────────┘
```

---

## Структура проекта

```
firescraper/
│
├── config/
│   └── topics.md                    # Конфигурация тем для мониторинга
│
├── src/
│   ├── __init__.py
│   ├── main.py                      # Точка входа, оркестрация pipeline
│   ├── config_loader.py             # Загрузка topics.md и .env
│   ├── scraper.py                   # Firecrawl интеграция
│   ├── deduplicator.py              # 3-уровневая дедупликация
│   ├── analyzer.py                  # Claude: извлечение фактов
│   ├── post_generator.py            # Claude: генерация постов
│   ├── storage.py                   # Работа с Markdown файлами
│   └── utils.py                     # Утилиты (хэши, расстояние, и т.д.)
│
├── data/
│   ├── news/                        # Новости по датам
│   │   └── YYYY-MM-DD.md           # Новости за день (автосоздаются)
│   │
│   ├── posts/
│   │   ├── long/                    # Длинные посты (LinkedIn, FB, VK)
│   │   │   └── YYYY-MM-DD.md       # Посты за день
│   │   │
│   │   └── short/                   # Короткие посты (X, Threads)
│   │       └── YYYY-MM-DD.md       # Посты за день
│   │
│   └── cache/                       # Кэш для дедупликации
│       ├── url_hashes.json          # Set URL хэшей
│       ├── titles.json              # Заголовки для сравнения
│       └── facts.json               # Извлеченные факты
│
├── requirements.txt                 # Python зависимости
├── .env.example                     # Пример переменных окружения
├── CLAUDE.md                        # Документация для Claude Code
└── plan.md                          # Этот файл
```

---

## Модули: Детальное описание

### 1. config_loader.py

**Функция:** Загрузить конфигурацию из `topics.md` и переменных окружения.

**Входные данные:**
- `config/topics.md` (Markdown)
- `.env` (переменные окружения)

**Возвращает:**
```python
{
    "topics": [
        {
            "name": "ИИ-агенты",
            "keywords": [
                "новые AI agents",
                "autonomous agents",
                "агентные системы"
            ]
        }
    ],
    "api": {
        "firecrawl_key": "...",
        "anthropic_key": "...",
        "anthropic_model": "claude-3-5-sonnet-20241022"
    },
    "sources": [
        "https://example.com/news",
        "https://techcrunch.com"
    ]
}
```

**Логика парсинга topics.md:**
```markdown
# ИИ-агенты
- новые AI agents
- autonomous agents
- агентные системы

# Другая тема
- ключевое слово 1
- ключевое слово 2
```

### 2. scraper.py

**Функция:** Собрать новости по заданным темам используя Firecrawl.

**Параметры:**
- `keywords: List[str]` - ключевые слова для поиска
- `hours_back: int = 24` - количество часов для поиска

**Возвращает:**
```python
[
    {
        "url": "https://...",
        "title": "Название новости",
        "content": "Основной текст новости...",
        "source": "techcrunch.com",
        "published_at": "2024-11-06T10:30:00Z",
        "theme": "ИИ-агенты"
    },
    ...
]
```

**Реализация:**
- Использовать Firecrawl API для web scraping
- Обработать ошибки (timeout, rate limit)
- Фильтровать результаты по дате (последние 24 часа)
- Нормализовать даты в ISO 8601

### 3. deduplicator.py

**Функция:** Удалить дубликаты из списка новостей (3-уровневая система).

**Уровень 1: URL-хэши (быстро, 100% точность)**
```python
def level1_url_dedup(news_list, cache):
    """
    - Вычислить SHA256 хэш URL
    - Проверить наличие в cache/url_hashes.json
    - Удалить дубликаты
    """
    url_hashes = load_json(cache)
    unique_news = []

    for news in news_list:
        url_hash = hash_url(news["url"])
        if url_hash not in url_hashes:
            unique_news.append(news)
            url_hashes.add(url_hash)

    return unique_news, url_hashes
```

**Уровень 2: Levenshtein distance заголовков (средне)**
```python
def level2_title_dedup(news_list, cache_titles):
    """
    - Вычислить расстояние Levenshtein между заголовками
    - Порог: если расстояние > 85% схожести = дубликат
    - Удалить более старые новости
    """
    unique = []
    for news in news_list:
        is_dup = False
        for cached_title in cache_titles:
            similarity = 1 - (levenshtein_distance(news["title"], cached_title)
                             / max(len(news["title"]), len(cached_title)))
            if similarity > 0.85:
                is_dup = True
                break

        if not is_dup:
            unique.append(news)

    return unique
```

**Уровень 3: Сравнение фактов (точно, дорого)**
```python
def level3_fact_dedup(news_list, cache_facts, analyzer):
    """
    - Использовать Claude для извлечения ключевых фактов
    - Сравнить факты из новостей
    - Если факты совпадают > 80% = дубликат
    """
    unique = []
    for news in news_list:
        facts = analyzer.extract_facts(news["content"])

        is_dup = False
        for cached_fact_set in cache_facts:
            similarity = compare_fact_sets(facts, cached_fact_set)
            if similarity > 0.80:
                is_dup = True
                break

        if not is_dup:
            unique.append(news)
            cache_facts.append(facts)

    return unique
```

**Выход:** список уникальных новостей

### 4. analyzer.py

**Функция:** Анализ новостей через Claude API.

**Методы:**
```python
def extract_facts(content: str) -> List[str]:
    """
    Извлечь ключевые факты из текста новости.

    Промпт: "Извлеки 5-7 ключевых фактов из этого текста о ИИ-агентах"

    Возвращает: список фактов
    """
    pass

def assess_relevance(news: dict, theme: str) -> float:
    """
    Оценить релевантность новости к теме (0-1).

    Промпт: "Насколько эта новость релевантна теме '{theme}'? Ответь числом 0-1"
    """
    pass

def extract_summary(content: str) -> str:
    """
    Создать краткое резюме новости для постов.

    Промпт: "Создай 1-2 предложения, суммирующих суть этой новости"
    """
    pass
```

### 5. post_generator.py

**Функция:** Генерировать посты для разных платформ.

**Методы:**

```python
def generate_long_post(news_summary: str, theme: str) -> str:
    """
    Генерировать длинный пост (LinkedIn, Facebook, VK).

    Требования:
    - 200-300 слов
    - Профессиональный тон
    - 2-3 хэштега
    - Может включать вопрос читателям

    Промпт:
    "Напиши пост для LinkedIn/FB/VK на основе новости о {theme}.

    Новость: {news_summary}

    Требования:
    - 200-300 слов
    - Профессиональный тон
    - Завершить с 2-3 хэштегами
    - Добавить вопрос читателям для engagement"
    """
    pass

def generate_short_post(news_summary: str, theme: str) -> str:
    """
    Генерировать короткий пост (X/Twitter, Threads).

    Требования:
    - 60-140 символов (оптимально для X)
    - Кратко и емко
    - 1-2 хэштега
    - Может быть интригующим

    Промпт:
    "Напиши краткий пост для X/Threads на основе новости о {theme}.

    Новость: {news_summary}

    Требования:
    - Макс 140 символов
    - Кратко и ясно
    - 1-2 хэштега
    - Интригующий тон"
    """
    pass
```

### 6. storage.py

**Функция:** Работа с Markdown файлами для новостей и постов.

**Форматы:**

**Новости (data/news/YYYY-MM-DD.md):**
```markdown
# Новости за 2024-11-06

## Тема: ИИ-агенты

### Новость 1
- **Источник:** TechCrunch
- **URL:** https://...
- **Опубликовано:** 2024-11-06 10:30:00 UTC
- **Резюме:** Краткое описание новости...

**Полный текст:**
Основной контент новости...

---

### Новость 2
...
```

**Длинные посты (data/posts/long/YYYY-MM-DD.md):**
```markdown
# Посты для LinkedIn, Facebook, VK - 2024-11-06

## Тема: ИИ-агенты

### Пост 1
**Платформы:** LinkedIn, Facebook, VK

[Текст поста 200-300 слов...]

---

### Пост 2
...
```

**Короткие посты (data/posts/short/YYYY-MM-DD.md):**
```markdown
# Посты для X, Threads - 2024-11-06

## Тема: ИИ-агенты

### Пост 1
**Платформы:** X, Threads

[Текст поста 60-140 символов...]

---

### Пост 2
...
```

**Методы:**
```python
def save_news(date: str, theme: str, news_list: List[dict]) -> str:
    """Сохранить новости в data/news/YYYY-MM-DD.md"""
    pass

def save_posts(date: str, theme: str, long_posts: List[str], short_posts: List[str]) -> tuple:
    """Сохранить посты в data/posts/long/ и short/"""
    pass

def load_cache() -> dict:
    """Загрузить кэш дедупликации из data/cache/"""
    pass

def save_cache(cache: dict) -> None:
    """Сохранить кэш дедупликации в data/cache/"""
    pass
```

### 7. main.py

**Функция:** Оркестрация всего pipeline.

```python
def main():
    # 1. Загрузить конфигурацию
    config = load_config()

    # 2. Для каждой темы выполнить scraping
    all_news = []
    for topic in config["topics"]:
        news = scrape_news(topic["keywords"], hours_back=24)
        all_news.extend(news)

    # 3. Дедупликация (3 уровня)
    cache = load_cache()
    unique_news = dedup_level1(all_news, cache)
    unique_news = dedup_level2(unique_news, cache)
    unique_news = dedup_level3(unique_news, cache, analyzer)
    save_cache(cache)

    # 4. Анализ новостей
    for news in unique_news:
        news["facts"] = analyzer.extract_facts(news["content"])
        news["summary"] = analyzer.extract_summary(news["content"])
        news["relevance"] = analyzer.assess_relevance(news, news["theme"])

    # 5. Фильтр по релевантности (>0.6)
    relevant_news = [n for n in unique_news if n["relevance"] > 0.6]

    # 6. Генерация постов
    long_posts = []
    short_posts = []

    for news in relevant_news:
        long = post_generator.generate_long_post(news["summary"], news["theme"])
        short = post_generator.generate_short_post(news["summary"], news["theme"])

        long_posts.append(long)
        short_posts.append(short)

    # 7. Сохранение
    today = datetime.now().strftime("%Y-%m-%d")
    save_news(today, relevant_news)
    save_posts(today, long_posts, short_posts)

    print(f"✅ Обработано {len(relevant_news)} новостей")
    print(f"✅ Создано {len(long_posts)} длинных постов")
    print(f"✅ Создано {len(short_posts)} коротких постов")

if __name__ == "__main__":
    main()
```

---

## Форматы данных

### topics.md

```markdown
# ИИ-агенты
- новые AI agents
- autonomous agents
- агентные системы
- multi-agent systems

# Другая тема
- ключевое слово 1
- ключевое слово 2
```

**Парсинг:**
- Заголовок `# ` = название темы
- Список маркированных пунктов = ключевые слова для поиска

### .env

```
FIRECRAWL_API_KEY=xxx
ANTHROPIC_API_KEY=xxx
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
```

### data/cache/url_hashes.json

```json
{
  "url_hashes": [
    "a1b2c3d4e5f6...",
    "f6e5d4c3b2a1..."
  ],
  "last_updated": "2024-11-06T12:00:00Z"
}
```

### data/cache/titles.json

```json
{
  "titles": [
    "OpenAI releases new autonomous agent",
    "Google announces multi-agent system",
    ...
  ],
  "last_updated": "2024-11-06T12:00:00Z"
}
```

### data/cache/facts.json

```json
{
  "facts_sets": [
    ["Fact 1", "Fact 2", "Fact 3"],
    ["Another fact 1", "Another fact 2"],
    ...
  ],
  "last_updated": "2024-11-06T12:00:00Z"
}
```

---

## Зависимости

**requirements.txt:**
```
firecrawl-py==0.0.x
anthropic==0.x.x
python-dotenv==1.0.x
levenshtein==0.23.x
```

---

## Команды разработки

```bash
# Установка
pip install -r requirements.txt

# Запуск агента (вручную)
python -m src.main

# Настройка cron для запуска каждый день в 8:00
0 8 * * * cd /Users/glebkalinin/ai_projects/firescraper && python -m src.main >> logs/cron.log 2>&1

# Проверка логов
tail -f logs/cron.log
```

---

## Интеграции API

### Firecrawl

```python
from firecrawl import FirecrawlApp

app = FirecrawlApp(api_key=os.getenv("FIRECRAWL_API_KEY"))

# Поиск новостей
result = app.scrape_url(url)
# или
result = app.search(query="AI agents", limit=10)
```

### Anthropic (Claude API)

```python
from anthropic import Anthropic

client = Anthropic()

response = client.messages.create(
    model=os.getenv("ANTHROPIC_MODEL"),
    max_tokens=1024,
    messages=[
        {
            "role": "user",
            "content": "Prompt здесь..."
        }
    ]
)

return response.content[0].text
```

---

## Обработка ошибок

- **Firecrawl timeout:** повтор с экспоненциальной задержкой
- **Rate limit:** добавить delay между запросами
- **Invalid API key:** вывести понятную ошибку
- **File write error:** создать папки если их нет (os.makedirs)
- **Claude API error:** логировать и пропустить это новость

---

## Расширения (будущее)

- Интеграция с социальными сетями для автопубликации
- Web UI для управления темами
- Dashboard с статистикой
- Email рассылка новостей
- Slack интеграция для уведомлений
