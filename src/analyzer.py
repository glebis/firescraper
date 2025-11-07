"""
Анализ новостей через LLM API (GROQ, Anthropic).
"""

import json
from typing import List, Dict, Any

from .llm_provider import LLMProvider
from .utils import log_info, log_error, log_debug


class NewsAnalyzer:
    """Анализатор новостей используя LLM API."""

    def __init__(self):
        """Инициализировать analyzer с универсальным LLM провайдером."""
        self.llm = LLMProvider()
        log_info(f"NewsAnalyzer инициализирован с провайдером: {self.llm.provider}")

    def extract_facts(self, content: str, max_facts: int = 7) -> List[str]:
        """
        Извлечь ключевые факты из текста новости.

        Args:
            content: Текстовое содержание новости
            max_facts: Максимальное количество фактов (default 7)

        Returns:
            Список ключевых фактов
        """
        try:
            log_debug(f"Извлекаю факты из контента ({len(content)} символов)")

            prompt = f"""Извлеки ровно {max_facts} ключевых фактов из этого текста новости о искусственном интеллекте.

Текст новости:
{content[:2000]}

Требования:
- Каждый факт должен быть кратким (1-2 предложения)
- Факты должны быть конкретными и проверяемыми
- Не включай общие утверждения или мнения

Верни ответ в формате JSON списка строк:
["факт 1", "факт 2", ..., "факт {max_facts}"]"""

            response_text = self.llm.generate(prompt, max_tokens=500)

            # Парсим JSON ответ
            try:
                facts = json.loads(response_text)
                if not isinstance(facts, list):
                    facts = [facts]
                # Убедимся, что все элементы - строки
                facts = [str(f) for f in facts]
                log_debug(f"Извлечено {len(facts)} фактов")
                return facts
            except json.JSONDecodeError:
                # Если JSON не валидный, пытаемся извлечь факты как список строк
                facts = [
                    line.strip()
                    for line in response_text.split("\n")
                    if line.strip() and not line.startswith("[")
                ]
                return facts[:max_facts]

        except Exception as e:
            log_error("Ошибка при извлечении фактов", e)
            return []

    def assess_relevance(self, news: Dict[str, Any], theme: str) -> float:
        """
        Оценить релевантность новости к заданной теме (0-1).

        Args:
            news: Словарь новости с полями: title, content
            theme: Название темы для оценки

        Returns:
            Оценка релевантности (0-1)
        """
        try:
            log_debug(f"Оцениваю релевантность к теме '{theme}'")

            # Объединяем заголовок и контент
            full_text = f"{news.get('title', '')} {news.get('content', '')}"[:2000]

            prompt = f"""Оцени релевантность новости к теме '{theme}' по шкале от 0.0 до 1.0.

Новость:
Заголовок: {news.get('title', 'N/A')}
Контент: {full_text[:500]}

Верни ТОЛЬКО число (например: 0.85). Без текста, без пояснений."""

            response_text = self.llm.generate(prompt, max_tokens=10)

            # Парсим оценку
            try:
                # Убираем все лишнее кроме числа
                response_text = response_text.strip()
                # Пытаемся найти число в ответе
                import re
                numbers = re.findall(r'0?\.\d+|[01]\.?\d*', response_text)
                if numbers:
                    score = float(numbers[0])
                    score = max(0, min(1, score))  # Убедимся, что в диапазоне [0, 1]
                    log_debug(f"Релевантность: {score:.2f}")
                    return score
                else:
                    # Если не удалось найти число - считаем релевантной
                    log_debug(f"Не найдено число в ответе, используем 0.8 по умолчанию")
                    return 0.8
            except ValueError:
                log_error(f"Не удалось парсить оценку релевантности: {response_text}")
                return 0.8  # Высокая оценка по умолчанию

        except Exception as e:
            log_error("Ошибка при оценке релевантности", e)
            return 0.5

    def extract_summary(self, content: str, max_words: int = 100) -> str:
        """
        Создать краткое резюме новости для генерации постов.

        Args:
            content: Текстовое содержание новости
            max_words: Максимум слов в резюме

        Returns:
            Краткое резюме новости
        """
        try:
            log_debug(f"Создаю резюме контента ({len(content)} символов)")

            prompt = f"""Создай краткое резюме (максимум {max_words} слов) этой новости о ИИ.

Контент новости:
{content[:2000]}

Требования:
- Краткое и ясное описание основных идей
- Понятно для непрофессионала
- Без излишних деталей
- Завершено полным предложением

Верни только резюме, без дополнительного текста:"""

            summary = self.llm.generate(prompt, max_tokens=300)
            word_count = len(summary.split())
            log_debug(f"Резюме создано ({word_count} слов)")

            return summary

        except Exception as e:
            log_error("Ошибка при создании резюме", e)
            # Возвращаем первые N слов как fallback
            words = content.split()[:max_words]
            return " ".join(words) + "..."

    def analyze_news(self, news: Dict[str, Any], theme: str) -> Dict[str, Any]:
        """
        Выполнить полный анализ новости.

        Args:
            news: Словарь новости
            theme: Название темы

        Returns:
            Новость с добавленными полями: facts, relevance, summary
        """
        log_info(f"Анализирую новость: {news['title'][:50]}...")

        # Извлекаем факты
        news["facts"] = self.extract_facts(news["content"])

        # Оцениваем релевантность
        news["relevance"] = self.assess_relevance(news, theme)

        # Создаем резюме
        news["summary"] = self.extract_summary(news["content"])

        return news
