"""
Утилиты для хеширования, строковых сравнений и логирования.
"""

import hashlib
import logging
from typing import List
from datetime import datetime


def setup_logger(name: str) -> logging.Logger:
    """Настроить логгер."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # Обработчик для файла
    handler = logging.FileHandler("logs/firescraper.log")
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)

    # Избегаем дублирования обработчиков
    if not logger.handlers:
        logger.addHandler(handler)

    return logger


logger = setup_logger(__name__)


def hash_url(url: str) -> str:
    """
    Вычислить SHA256 хеш URL.

    Args:
        url: URL для хеширования

    Returns:
        Hex строка хеша
    """
    return hashlib.sha256(url.encode()).hexdigest()


def levenshtein_distance(s1: str, s2: str) -> int:
    """
    Вычислить расстояние Levenshtein между двумя строками.

    Это количество одиночных символов, которые нужно изменить,
    чтобы преобразовать s1 в s2.

    Args:
        s1: Первая строка
        s2: Вторая строка

    Returns:
        Расстояние Levenshtein
    """
    # Нормализация: привести к нижнему регистру для сравнения
    s1 = s1.lower().strip()
    s2 = s2.lower().strip()

    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)

    if len(s2) == 0:
        return len(s1)

    # Используем динамическое программирование
    previous_row = range(len(s2) + 1)

    for i, c1 in enumerate(s1):
        current_row = [i + 1]

        for j, c2 in enumerate(s2):
            # Стоимость вставки, удаления или замены
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)

            current_row.append(min(insertions, deletions, substitutions))

        previous_row = current_row

    return previous_row[-1]


def calculate_similarity(s1: str, s2: str) -> float:
    """
    Вычислить процент схожести между двумя строками (0-1).

    Использует расстояние Levenshtein.

    Args:
        s1: Первая строка
        s2: Вторая строка

    Returns:
        Схожесть от 0 (полностью разные) до 1 (идентичные)
    """
    max_len = max(len(s1), len(s2))

    if max_len == 0:
        return 1.0

    distance = levenshtein_distance(s1, s2)
    similarity = 1 - (distance / max_len)

    return max(0, min(1, similarity))  # Убедиться, что в диапазоне [0, 1]


def compare_fact_sets(facts1: List[str], facts2: List[str], threshold: float = 0.6) -> float:
    """
    Сравнить два набора фактов и вернуть процент схожести.

    Использует сравнение отдельных фактов через Levenshtein distance.

    Args:
        facts1: Первый набор фактов
        facts2: Второй набор фактов
        threshold: Минимальный уровень схожести для совпадения факта (default 0.6)

    Returns:
        Процент совпадающих фактов (0-1)
    """
    if not facts1 or not facts2:
        return 0.0

    matched = 0

    # Для каждого факта в facts1 пытаемся найти похожий в facts2
    for fact1 in facts1:
        for fact2 in facts2:
            if calculate_similarity(fact1, fact2) > threshold:
                matched += 1
                break  # Найден совпадение, переходим к следующему факту

    # Возвращаем процент совпадений относительно большего набора
    max_facts = max(len(facts1), len(facts2))
    return matched / max_facts


def normalize_text(text: str) -> str:
    """
    Нормализировать текст для сравнения.

    - Привести к нижнему регистру
    - Удалить лишние пробелы
    - Удалить пунктуацию

    Args:
        text: Текст для нормализации

    Returns:
        Нормализированный текст
    """
    import re

    # Нижний регистр
    text = text.lower()

    # Удалить пунктуацию (оставить только буквы, цифры и пробелы)
    text = re.sub(r"[^\w\s]", "", text)

    # Удалить лишние пробелы
    text = " ".join(text.split())

    return text


def log_info(message: str) -> None:
    """Логировать информационное сообщение."""
    logger.info(message)


def log_error(message: str, exception: Exception = None) -> None:
    """Логировать ошибку."""
    if exception:
        logger.error(f"{message}: {exception}", exc_info=True)
    else:
        logger.error(message)


def log_debug(message: str) -> None:
    """Логировать отладочное сообщение."""
    logger.debug(message)
