"""
Работа с хранилищем (Markdown файлы для новостей и постов).
"""

from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from .utils import log_info, log_error, log_debug


class NewsStorage:
    """Управление хранилищем новостей и постов в Markdown формате."""

    def __init__(self):
        """Инициализировать storage и создать необходимые папки."""
        self.news_dir = Path("data/news")
        self.long_posts_dir = Path("data/posts/long")
        self.short_posts_dir = Path("data/posts/short")

        # Создаем папки если их нет
        self.news_dir.mkdir(parents=True, exist_ok=True)
        self.long_posts_dir.mkdir(parents=True, exist_ok=True)
        self.short_posts_dir.mkdir(parents=True, exist_ok=True)

        log_info("NewsStorage инициализирован")

    def save_news(
        self, date: str, news_items: List[Dict[str, Any]], organize_by_theme: bool = True
    ) -> str:
        """
        Сохранить новости в Markdown файл.

        Args:
            date: Дата в формате YYYY-MM-DD
            news_items: Список новостей с полями: title, url, content, source, published_at, theme
            organize_by_theme: Организовать по темам (default True)

        Returns:
            Путь к сохраненному файлу
        """
        try:
            file_path = self.news_dir / f"{date}.md"

            log_info(f"Сохраняю {len(news_items)} новостей в {file_path}")

            content = f"# Новости за {date}\n\n"

            if organize_by_theme:
                # Группируем по темам
                news_by_theme = {}
                for news in news_items:
                    theme = news.get("theme", "Другое")
                    if theme not in news_by_theme:
                        news_by_theme[theme] = []
                    news_by_theme[theme].append(news)

                # Записываем по темам
                for theme in sorted(news_by_theme.keys()):
                    content += f"## Тема: {theme}\n\n"

                    for i, news in enumerate(news_by_theme[theme], 1):
                        content += self._format_news_item(news, i)

            else:
                # Просто списываем все новости
                for i, news in enumerate(news_items, 1):
                    content += self._format_news_item(news, i)

            # Сохраняем файл
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

            log_info(f"Новости сохранены в {file_path}")

            return str(file_path)

        except Exception as e:
            log_error(f"Ошибка при сохранении новостей", e)
            return ""

    def save_posts(
        self, date: str, theme: str, long_posts: List[str], short_posts: List[str]
    ) -> tuple:
        """
        Сохранить посты в Markdown файлы.

        Args:
            date: Дата в формате YYYY-MM-DD
            theme: Тема новостей
            long_posts: Список длинных постов
            short_posts: Список коротких постов

        Returns:
            (путь_к_длинным_постам, путь_к_коротким_постам)
        """
        try:
            long_file_path = self._save_long_posts(date, theme, long_posts)
            short_file_path = self._save_short_posts(date, theme, short_posts)

            return (long_file_path, short_file_path)

        except Exception as e:
            log_error(f"Ошибка при сохранении постов", e)
            return ("", "")

    def _save_long_posts(self, date: str, theme: str, posts: List[str]) -> str:
        """Сохранить длинные посты."""
        file_path = self.long_posts_dir / f"{date}.md"

        log_info(f"Сохраняю {len(posts)} длинных постов в {file_path}")

        content = f"# Посты для LinkedIn, Facebook, VK - {date}\n\n"
        content += f"## Тема: {theme}\n\n"

        for i, post in enumerate(posts, 1):
            content += f"### Пост {i}\n"
            content += f"**Платформы:** LinkedIn, Facebook, VK\n\n"
            content += post
            content += "\n\n---\n\n"

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        log_info(f"Длинные посты сохранены в {file_path}")

        return str(file_path)

    def _save_short_posts(self, date: str, theme: str, posts: List[str]) -> str:
        """Сохранить короткие посты."""
        file_path = self.short_posts_dir / f"{date}.md"

        log_info(f"Сохраняю {len(posts)} коротких постов в {file_path}")

        content = f"# Посты для X, Threads - {date}\n\n"
        content += f"## Тема: {theme}\n\n"

        for i, post in enumerate(posts, 1):
            content += f"### Пост {i}\n"
            content += f"**Платформы:** X, Threads\n\n"
            content += post
            content += "\n\n---\n\n"

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        log_info(f"Короткие посты сохранены в {file_path}")

        return str(file_path)

    @staticmethod
    def _format_news_item(news: Dict[str, Any], number: int) -> str:
        """Форматировать одну новость в Markdown."""
        title = news.get("title", "Без названия")
        url = news.get("url", "")
        source = news.get("source", "Неизвестный источник")
        published_at = news.get("published_at", "Дата не указана")
        content = news.get("content", "Контент не доступен")
        relevance = news.get("relevance", 1.0)

        formatted = f"### Новость {number}\n"
        formatted += f"- **Название:** {title}\n"
        formatted += f"- **Источник:** {source}\n"
        formatted += f"- **URL:** {url}\n"
        formatted += f"- **Опубликовано:** {published_at}\n"
        formatted += f"- **Релевантность:** {relevance:.0%}\n"

        if "summary" in news:
            formatted += f"\n**Резюме:** {news['summary']}\n"

        formatted += f"\n**Полный текст:**\n\n{content}\n\n"

        if "facts" in news and news["facts"]:
            formatted += f"**Ключевые факты:**\n"
            for fact in news["facts"]:
                formatted += f"- {fact}\n"
            formatted += "\n"

        formatted += "---\n\n"

        return formatted

    def list_news_files(self) -> List[str]:
        """Получить список файлов новостей."""
        files = sorted(self.news_dir.glob("*.md"), reverse=True)
        return [f.name for f in files]

    def list_long_post_files(self) -> List[str]:
        """Получить список файлов длинных постов."""
        files = sorted(self.long_posts_dir.glob("*.md"), reverse=True)
        return [f.name for f in files]

    def list_short_post_files(self) -> List[str]:
        """Получить список файлов коротких постов."""
        files = sorted(self.short_posts_dir.glob("*.md"), reverse=True)
        return [f.name for f in files]

    def get_latest_news_file(self) -> Path:
        """Получить путь к последнему файлу новостей."""
        files = sorted(self.news_dir.glob("*.md"), reverse=True)
        return files[0] if files else None

    def get_latest_long_posts_file(self) -> Path:
        """Получить путь к последнему файлу длинных постов."""
        files = sorted(self.long_posts_dir.glob("*.md"), reverse=True)
        return files[0] if files else None

    def get_latest_short_posts_file(self) -> Path:
        """Получить путь к последнему файлу коротких постов."""
        files = sorted(self.short_posts_dir.glob("*.md"), reverse=True)
        return files[0] if files else None
