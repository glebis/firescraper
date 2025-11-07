"""
Scraper для сбора новостей используя Firecrawl API.
"""

import time
from typing import List, Dict, Any
from datetime import datetime, timedelta
from urllib.parse import urljoin, urlparse

try:
    from firecrawl import Firecrawl
except ImportError:
    Firecrawl = None

from .utils import log_info, log_error, log_debug


class NewsScraper:
    """Класс для скрейпинга новостей через Firecrawl."""

    def __init__(self, api_key: str):
        """
        Инициализировать scraper.

        Args:
            api_key: API ключ для Firecrawl
        """
        if Firecrawl is None:
            raise ImportError(
                "firecrawl не установлен. Установите через: pip install firecrawl-py"
            )

        self.app = Firecrawl(api_key=api_key)
        self.rate_limit_delay = 1  # Задержка между запросами (в секундах)

    def scrape_news(
        self, keywords: List[str], theme: str, hours_back: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Собрать новости по ключевым словам.

        Использует поиск через Google News или других источников.

        Args:
            keywords: Список ключевых слов для поиска
            theme: Название темы (для категоризации)
            hours_back: Количество часов для поиска (default 24)

        Returns:
            Список новостей с полями:
            {
                "url": "...",
                "title": "...",
                "content": "...",
                "source": "...",
                "published_at": "...",
                "theme": "..."
            }
        """
        all_news = []
        cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)

        log_info(f"Начинаю поиск новостей для темы '{theme}' с {len(keywords)} ключевыми словами")

        for keyword in keywords:
            try:
                log_debug(f"Поиск по ключевому слову: {keyword}")

                # Используем Google News через поиск
                search_query = f"'{keyword}' news after:{cutoff_time.strftime('%Y-%m-%d')}"

                # Скрейпим результаты поиска
                news_items = self._search_news(search_query, theme)

                all_news.extend(news_items)

                # Соблюдаем rate limit
                time.sleep(self.rate_limit_delay)

            except Exception as e:
                log_error(f"Ошибка при поиске по ключевому слову '{keyword}'", e)
                continue

        log_info(f"Собрано {len(all_news)} новостей по теме '{theme}'")

        return all_news

    def _search_news(self, query: str, theme: str) -> List[Dict[str, Any]]:
        """
        Выполнить поиск новостей через Firecrawl search API.

        Args:
            query: Поисковый запрос
            theme: Название темы

        Returns:
            Список новостей
        """
        news_items = []

        try:
            log_debug(f"Поиск через Firecrawl: {query}")

            # Используем встроенный метод search() Firecrawl
            result = self.app.search(query, limit=5)

            # Обрабатываем результаты
            if hasattr(result, 'web') and result.web:
                for item in result.web:
                    news_item = {
                        "url": item.url,
                        "title": item.title,
                        "content": item.description or "",
                        "source": urlparse(item.url).netloc,
                        "published_at": datetime.utcnow().isoformat() + "Z",
                        "theme": theme,
                    }
                    news_items.append(news_item)

                log_debug(f"Найдено {len(news_items)} новостей")

        except Exception as e:
            log_error(f"Ошибка при поиске новостей: {query}", e)

        return news_items

    def _scrape_news_sources(self, query: str, theme: str) -> List[Dict[str, Any]]:
        """
        Скрейпить известные новостные источники.

        Args:
            query: Поисковый запрос (для фильтрации)
            theme: Название темы

        Returns:
            Список новостей
        """
        news_items = []

        # Список известных новостных источников для скрейпинга
        sources = [
            "https://news.ycombinator.com/",
            "https://techcrunch.com/",
            "https://thehackernews.com/",
            "https://arxiv.org/",
        ]

        for source in sources:
            try:
                log_debug(f"Скрейпим источник: {source}")

                # Скрейпим страницу источника
                result = self.app.scrape(source)

                if result and "markdown" in result:
                    # Парсим контент
                    news_items.extend(
                        self._parse_source_content(
                            result["markdown"], source, theme, query
                        )
                    )

                time.sleep(self.rate_limit_delay)

            except Exception as e:
                log_error(f"Ошибка при скрейпинге источника {source}", e)
                continue

        return news_items

    def _parse_source_content(
        self, content: str, source: str, theme: str, query: str
    ) -> List[Dict[str, Any]]:
        """
        Парсить контент источника и извлечь новости.

        Args:
            content: Текстовый контент страницы
            source: URL источника
            theme: Название темы
            query: Поисковый запрос (для фильтрации)

        Returns:
            Список новостей
        """
        # Это базовая реализация - в реальности нужна более сложная парсинг
        news_items = []

        # Для простоты: если контент содержит ключевые слова из query,
        # создаем новость

        query_words = query.lower().split()

        if any(word in content.lower() for word in query_words):
            # Извлекаем заголовок и контент (упрощенно)
            lines = content.split("\n")

            title = lines[0] if lines else "Заголовок не найден"
            summary = " ".join(lines[:5]) if len(lines) > 1 else content[:200]

            news_item = {
                "url": source,
                "title": title[:200],  # Ограничение длины
                "content": summary[:1000],
                "source": urlparse(source).netloc,
                "published_at": datetime.utcnow().isoformat() + "Z",
                "theme": theme,
            }

            news_items.append(news_item)

        return news_items

    def scrape_url(self, url: str) -> Dict[str, Any]:
        """
        Скрейпить конкретный URL.

        Args:
            url: URL для скрейпинга

        Returns:
            Контент с полей: markdown, content, title, и т.д.
        """
        try:
            log_debug(f"Скрейпим URL: {url}")
            result = self.app.scrape(url)
            return result
        except Exception as e:
            log_error(f"Ошибка при скрейпинге URL {url}", e)
            return {}
