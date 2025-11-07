"""
3-уровневая система дедупликации новостей.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Set, Tuple

from .utils import (
    hash_url,
    calculate_similarity,
    compare_fact_sets,
    log_info,
    log_debug,
    log_error,
)
from .config_loader import get_cache_path


class Deduplicator:
    """Система дедупликации с 3 уровнями проверки."""

    def __init__(self):
        """Инициализировать deduplicator и загрузить кэш."""
        self.cache_dir = Path("data/cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Загружаем кэш
        self.url_hashes: Set[str] = self._load_url_cache()
        self.cached_titles: List[str] = self._load_titles_cache()
        self.cached_facts: List[List[str]] = self._load_facts_cache()

        log_info("Deduplicator инициализирован")
        log_debug(
            f"Кэш: {len(self.url_hashes)} URL, {len(self.cached_titles)} заголовков, "
            f"{len(self.cached_facts)} наборов фактов"
        )

    def deduplicate(
        self, news_list: List[Dict[str, Any]], analyzer=None
    ) -> List[Dict[str, Any]]:
        """
        Применить 3-уровневую дедупликацию.

        Args:
            news_list: Список новостей для дедупликации
            analyzer: Объект analyzer для извлечения фактов (опционально)

        Returns:
            Список уникальных новостей
        """
        log_info(f"Начинаю дедупликацию {len(news_list)} новостей")

        # Уровень 1: URL-хеши (быстро, 100% точность)
        unique_news = self._level1_url_dedup(news_list)
        log_info(f"После уровня 1 (URL): осталось {len(unique_news)} новостей")

        # Уровень 2: Levenshtein distance заголовков
        unique_news = self._level2_title_dedup(unique_news)
        log_info(f"После уровня 2 (заголовки): осталось {len(unique_news)} новостей")

        # Уровень 3: Сравнение фактов (если есть analyzer)
        if analyzer:
            unique_news = self._level3_fact_dedup(unique_news, analyzer)
            log_info(f"После уровня 3 (факты): осталось {len(unique_news)} новостей")

        # Сохраняем обновленный кэш
        self.save_cache()

        return unique_news

    def _level1_url_dedup(self, news_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Уровень 1: Дедупликация по URL-хешам (быстро, 100% точность).

        Args:
            news_list: Список новостей

        Returns:
            Отфильтрованный список новостей
        """
        unique_news = []

        for news in news_list:
            url_hash = hash_url(news["url"])

            if url_hash not in self.url_hashes:
                unique_news.append(news)
                self.url_hashes.add(url_hash)
                log_debug(f"Новая новость (URL): {news['title'][:50]}...")
            else:
                log_debug(f"Дубликат (URL): {news['title'][:50]}...")

        return unique_news

    def _level2_title_dedup(
        self, news_list: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Уровень 2: Дедупликация по заголовкам (Levenshtein distance).

        Порог: 85% схожести = дубликат

        Args:
            news_list: Список новостей

        Returns:
            Отфильтрованный список новостей
        """
        threshold = 0.85
        unique_news = []

        for news in news_list:
            title = news["title"]

            # Проверяем против кэшированных заголовков
            is_duplicate = False

            for cached_title in self.cached_titles:
                similarity = calculate_similarity(title, cached_title)

                if similarity > threshold:
                    is_duplicate = True
                    log_debug(
                        f"Дубликат (заголовок): {title[:50]}... "
                        f"(сходство {similarity:.1%})"
                    )
                    break

            if not is_duplicate:
                unique_news.append(news)
                self.cached_titles.append(title)
                log_debug(f"Новая новость (заголовок): {title[:50]}...")

        return unique_news

    def _level3_fact_dedup(
        self, news_list: List[Dict[str, Any]], analyzer
    ) -> List[Dict[str, Any]]:
        """
        Уровень 3: Дедупликация по фактам.

        Извлекает факты через Claude и сравнивает их.

        Args:
            news_list: Список новостей
            analyzer: Объект analyzer для извлечения фактов

        Returns:
            Отфильтрованный список новостей
        """
        threshold = 0.80
        unique_news = []

        for news in news_list:
            try:
                # Извлекаем факты из новости
                facts = analyzer.extract_facts(news["content"])

                # Проверяем против кэшированных фактов
                is_duplicate = False

                for cached_facts in self.cached_facts:
                    similarity = compare_fact_sets(facts, cached_facts)

                    if similarity > threshold:
                        is_duplicate = True
                        log_debug(
                            f"Дубликат (факты): {news['title'][:50]}... "
                            f"(сходство {similarity:.1%})"
                        )
                        break

                if not is_duplicate:
                    unique_news.append(news)
                    self.cached_facts.append(facts)
                    log_debug(f"Новая новость (факты): {news['title'][:50]}...")

            except Exception as e:
                # Если ошибка в извлечении фактов, сохраняем новость
                log_error(
                    f"Ошибка при извлечении фактов для '{news['title']}'", e
                )
                unique_news.append(news)

        return unique_news

    def save_cache(self) -> None:
        """Сохранить кэш дедупликации."""
        try:
            # Сохраняем URL хэши
            url_cache_path = self.cache_dir / "url_hashes.json"
            with open(url_cache_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "url_hashes": list(self.url_hashes),
                        "last_updated": self._get_timestamp(),
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )

            # Сохраняем заголовки
            titles_cache_path = self.cache_dir / "titles.json"
            with open(titles_cache_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "titles": self.cached_titles,
                        "last_updated": self._get_timestamp(),
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )

            # Сохраняем факты
            facts_cache_path = self.cache_dir / "facts.json"
            with open(facts_cache_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "facts_sets": self.cached_facts,
                        "last_updated": self._get_timestamp(),
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )

            log_info("Кэш дедупликации сохранен")

        except Exception as e:
            log_error("Ошибка при сохранении кэша дедупликации", e)

    def _load_url_cache(self) -> Set[str]:
        """Загрузить кэш URL хешей."""
        cache_path = self.cache_dir / "url_hashes.json"

        if cache_path.exists():
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return set(data.get("url_hashes", []))
            except Exception as e:
                log_error("Ошибка при загрузке кэша URL", e)

        return set()

    def _load_titles_cache(self) -> List[str]:
        """Загрузить кэш заголовков."""
        cache_path = self.cache_dir / "titles.json"

        if cache_path.exists():
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("titles", [])
            except Exception as e:
                log_error("Ошибка при загрузке кэша заголовков", e)

        return []

    def _load_facts_cache(self) -> List[List[str]]:
        """Загрузить кэш фактов."""
        cache_path = self.cache_dir / "facts.json"

        if cache_path.exists():
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("facts_sets", [])
            except Exception as e:
                log_error("Ошибка при загрузке кэша фактов", e)

        return []

    @staticmethod
    def _get_timestamp() -> str:
        """Получить текущий timestamp в ISO 8601 формате."""
        from datetime import datetime
        return datetime.utcnow().isoformat() + "Z"
