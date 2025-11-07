"""
Загрузка конфигурации из topics.md и переменных окружения.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Any
from dotenv import load_dotenv


def load_config() -> Dict[str, Any]:
    """
    Загрузить полную конфигурацию проекта.

    Возвращает:
        {
            "topics": [...],
            "api": {
                "firecrawl_key": "...",
                "anthropic_key": "...",
                "anthropic_model": "claude-3-5-sonnet-20241022"
            }
        }
    """
    # Загружаем переменные окружения из .env
    load_dotenv()

    # Парсим topics.md
    topics = parse_topics()

    # Проверяем наличие API ключей
    firecrawl_key = os.getenv("FIRECRAWL_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")

    if not firecrawl_key:
        raise ValueError("Не найден FIRECRAWL_API_KEY в .env файле")
    if not anthropic_key:
        raise ValueError("Не найден ANTHROPIC_API_KEY в .env файле")

    # Собираем конфигурацию
    config = {
        "topics": topics,
        "api": {
            "firecrawl_key": firecrawl_key,
            "anthropic_key": anthropic_key,
            "anthropic_model": os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
        }
    }

    return config


def parse_topics() -> List[Dict[str, Any]]:
    """
    Парсить topics.md и вернуть список тем с ключевыми словами.

    Формат topics.md:
    # Название темы
    - ключевое слово 1
    - ключевое слово 2

    # Другая тема
    - ключевое слово 3

    Возвращает:
        [
            {
                "name": "Название темы",
                "keywords": ["ключевое слово 1", "ключевое слово 2"]
            },
            ...
        ]
    """
    topics_file = Path("config/topics.md")

    if not topics_file.exists():
        raise FileNotFoundError(f"Файл {topics_file} не найден")

    topics = []
    current_topic = None

    with open(topics_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            # Пропускаем пустые строки
            if not line:
                continue

            # Заголовок темы (H1)
            if line.startswith("# "):
                if current_topic:
                    topics.append(current_topic)

                topic_name = line[2:].strip()
                current_topic = {
                    "name": topic_name,
                    "keywords": []
                }

            # Ключевое слово (маркированный пункт)
            elif line.startswith("- ") and current_topic:
                keyword = line[2:].strip()
                if keyword:
                    current_topic["keywords"].append(keyword)

    # Добавляем последнюю тему
    if current_topic:
        topics.append(current_topic)

    if not topics:
        raise ValueError("В topics.md не найдены темы")

    return topics


def get_cache_path(cache_type: str) -> Path:
    """Получить путь к файлу кэша."""
    cache_dir = Path("data/cache")
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir / f"{cache_type}.json"
