"""
Генерация постов для разных социальных сетей на основе новостей.
"""

from typing import List, Dict, Any

from .llm_provider import LLMProvider
from .utils import log_info, log_error, log_debug


class PostGenerator:
    """Генератор постов для разных платформ."""

    def __init__(self):
        """Инициализировать generator с универсальным LLM провайдером."""
        self.llm = LLMProvider()
        log_info(f"PostGenerator инициализирован с провайдером: {self.llm.provider}")

    def generate_long_post(self, news_summary: str, theme: str) -> str:
        """
        Генерировать длинный пост (LinkedIn, Facebook, VK).

        Требования:
        - 200-300 слов
        - Профессиональный тон
        - 2-3 хэштага
        - Вопрос читателям для engagement

        Args:
            news_summary: Резюме новости
            theme: Название темы

        Returns:
            Текст длинного поста
        """
        try:
            log_debug("Генерирую длинный пост")

            prompt = f"""Напиши пост для LinkedIn/Facebook/VK на основе новости о {theme}.

Новость:
{news_summary}

Требования:
- 200-300 слов
- Профессиональный, информативный тон
- Должен быть интересен для профессионалов и любителей технологий
- Завершить с 2-3 релевантными хэштегами
- Добавить в конец вопрос читателям для engagement (например, "Как вы думаете...")
- Можно использовать bullet points для улучшения читаемости
- Включить контекст: почему это важно

Верни только пост, без дополнительного текста:"""

            post = self.llm.generate(prompt, max_tokens=800)
            word_count = len(post.split())
            log_debug(f"Длинный пост создан ({word_count} слов)")

            return post

        except Exception as e:
            log_error("Ошибка при генерации длинного поста", e)
            return f"Новость о {theme}: {news_summary}"

    def generate_short_post(self, news_summary: str, theme: str) -> str:
        """
        Генерировать короткий пост (X/Twitter, Threads).

        Требования:
        - 60-140 символов для оптимальности на X
        - Кратко и емко
        - 1-2 хэштага
        - Интригующий/привлекающий тон

        Args:
            news_summary: Резюме новости
            theme: Название темы

        Returns:
            Текст короткого поста
        """
        try:
            log_debug("Генерирую короткий пост")

            prompt = f"""Напиши краткий пост для X/Threads на основе новости о {theme}.

Новость:
{news_summary}

Требования:
- Максимум 140 символов (оптимально 100-120)
- Кратко и ясно
- 1-2 хэштага
- Интригующий, привлекающий тон
- Может быть в виде вопроса или утверждения
- Может включать эмодзи для выразительности
- Должен мотивировать к клику/взаимодействию

Верни только пост, без дополнительного текста:"""

            post = self.llm.generate(prompt, max_tokens=150)
            char_count = len(post)
            log_debug(f"Короткий пост создан ({char_count} символов)")

            return post

        except Exception as e:
            log_error("Ошибка при генерации короткого поста", e)
            # Fallback: создаем простой короткий пост
            return f"Новое в {theme}: {news_summary[:100]}... #AI"

    def generate_posts(
        self, news_items: List[Dict[str, Any]]
    ) -> Dict[str, List[str]]:
        """
        Генерировать посты для всех новостей.

        Args:
            news_items: Список новостей с полями: summary, theme

        Returns:
            {
                "long_posts": [...],
                "short_posts": [...]
            }
        """
        long_posts = []
        short_posts = []

        log_info(f"Генерирую посты для {len(news_items)} новостей")

        for i, news in enumerate(news_items, 1):
            log_debug(f"Генерирую посты {i}/{len(news_items)}")

            try:
                long_post = self.generate_long_post(news["summary"], news["theme"])
                short_post = self.generate_short_post(news["summary"], news["theme"])

                long_posts.append(long_post)
                short_posts.append(short_post)

            except Exception as e:
                log_error(f"Ошибка при генерации постов для новости {i}", e)
                # Добавляем fallback посты
                long_posts.append(f"Новость: {news['summary']}")
                short_posts.append(f"{news['theme']}: {news['summary'][:100]}...")

        log_info(f"Сгенерировано {len(long_posts)} длинных и {len(short_posts)} коротких постов")

        return {
            "long_posts": long_posts,
            "short_posts": short_posts,
        }
