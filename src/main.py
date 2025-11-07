"""
Главный файл агента для мониторинга новостей и генерации постов.
"""

import sys
from datetime import datetime

from .config_loader import load_config
from .scraper import NewsScraper
from .deduplicator import Deduplicator
from .analyzer import NewsAnalyzer
from .post_generator import PostGenerator
from .storage import NewsStorage
from .utils import log_info, log_error, setup_logger


def main():
    """
    Запустить полный pipeline обработки новостей.

    Pipeline:
    1. Загрузить конфигурацию
    2. Собрать новости (Firecrawl)
    3. Дедупликация (3 уровня)
    4. Анализ (Claude)
    5. Генерация постов
    6. Сохранение результатов
    """
    logger = setup_logger(__name__)
    log_info("=" * 60)
    log_info("Запуск agenta Firescraper")
    log_info("=" * 60)

    try:
        # ========== Шаг 1: Загружаем конфигурацию ==========
        log_info("Шаг 1: Загрузка конфигурации...")
        config = load_config()
        topics = config["topics"]
        api_config = config["api"]

        log_info(f"Загружено {len(topics)} тем для мониторинга")
        for topic in topics:
            log_info(f"  - {topic['name']} ({len(topic['keywords'])} ключевых слов)")

        # ========== Шаг 2: Инициализируем компоненты ==========
        log_info("\nШаг 2: Инициализация компонентов...")

        scraper = NewsScraper(api_key=api_config["firecrawl_key"])
        deduplicator = Deduplicator()
        analyzer = NewsAnalyzer()
        post_generator = PostGenerator()
        storage = NewsStorage()

        log_info("Все компоненты инициализированы")

        # ========== Шаг 3: Собираем новости ==========
        log_info("\nШаг 3: Сбор новостей...")

        all_news = []

        for topic in topics:
            log_info(f"Собираю новости для темы: {topic['name']}")

            try:
                news_items = scraper.scrape_news(
                    keywords=topic["keywords"],
                    theme=topic["name"],
                    hours_back=24,
                )

                log_info(f"  ✓ Собрано {len(news_items)} новостей")
                all_news.extend(news_items)

            except Exception as e:
                log_error(f"Ошибка при сборе новостей для темы '{topic['name']}'", e)

        if not all_news:
            log_info("❌ Новости не найдены. Завершаю работу.")
            return

        log_info(f"✓ Всего собрано {len(all_news)} новостей")

        # ========== Шаг 4: Дедупликация ==========
        log_info("\nШаг 4: Дедупликация новостей (3 уровня)...")

        unique_news = deduplicator.deduplicate(all_news, analyzer=analyzer)

        log_info(f"✓ Уникальных новостей: {len(unique_news)}/{len(all_news)}")

        if not unique_news:
            log_info("❌ После дедупликации новостей не осталось. Завершаю работу.")
            return

        # ========== Шаг 5: Анализ новостей ==========
        log_info("\nШаг 5: Анализ новостей (факты, резюме, релевантность)...")

        analyzed_news = []

        for i, news in enumerate(unique_news, 1):
            try:
                log_info(f"  Анализирую новость {i}/{len(unique_news)}: {news['title'][:50]}...")

                analyzed = analyzer.analyze_news(news, news["theme"])
                analyzed_news.append(analyzed)

            except Exception as e:
                log_error(f"Ошибка при анализе новости {i}", e)
                continue

        log_info(f"✓ Проанализировано {len(analyzed_news)} новостей")

        # ========== Шаг 6: Фильтрация по релевантности ==========
        log_info("\nШаг 6: Фильтрация по релевантности (минимум 0.6)...")

        relevance_threshold = 0.6
        relevant_news = [n for n in analyzed_news if n.get("relevance", 0) >= relevance_threshold]

        log_info(f"✓ Релевантных новостей: {len(relevant_news)}/{len(analyzed_news)}")

        if not relevant_news:
            log_info("❌ Нет релевантных новостей. Завершаю работу.")
            return

        # ========== Шаг 7: Генерация постов ==========
        log_info("\nШаг 7: Генерация постов для социальных сетей...")

        posts_data = post_generator.generate_posts(relevant_news)

        log_info(f"✓ Сгенерировано {len(posts_data['long_posts'])} длинных постов")
        log_info(f"✓ Сгенерировано {len(posts_data['short_posts'])} коротких постов")

        # ========== Шаг 8: Сохранение результатов ==========
        log_info("\nШаг 8: Сохранение результатов...")

        today = datetime.utcnow().strftime("%Y-%m-%d")

        # Сохраняем новости
        news_file = storage.save_news(today, relevant_news)
        log_info(f"  ✓ Новости сохранены: {news_file}")

        # Сохраняем посты (для первой темы как примера)
        if relevant_news:
            theme = relevant_news[0].get("theme", "Новости")
            long_posts_file, short_posts_file = storage.save_posts(
                today, theme, posts_data["long_posts"], posts_data["short_posts"]
            )
            log_info(f"  ✓ Длинные посты: {long_posts_file}")
            log_info(f"  ✓ Короткие посты: {short_posts_file}")

        # ========== Итоговый отчет ==========
        log_info("\n" + "=" * 60)
        log_info("✅ УСПЕШНО!")
        log_info("=" * 60)
        log_info(f"Дата обработки: {today}")
        log_info(f"Собрано новостей: {len(all_news)}")
        log_info(f"Уникальных новостей: {len(unique_news)}")
        log_info(f"Релевантных новостей: {len(relevant_news)}")
        log_info(f"Сгенерировано длинных постов: {len(posts_data['long_posts'])}")
        log_info(f"Сгенерировано коротких постов: {len(posts_data['short_posts'])}")
        log_info("=" * 60)

    except Exception as e:
        log_error("❌ КРИТИЧЕСКАЯ ОШИБКА", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
