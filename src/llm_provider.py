"""
Универсальный провайдер LLM для поддержки разных API (GROQ, Anthropic).
"""

import os
from typing import Optional

from .utils import log_info, log_error, log_debug


class LLMProvider:
    """Универсальный класс для работы с разными LLM провайдерами."""

    def __init__(self, provider: Optional[str] = None):
        """
        Инициализировать LLM провайдера.

        Args:
            provider: Название провайдера ('groq' или 'anthropic').
                     Если None, читается из LLM_PROVIDER в .env
        """
        self.provider = provider or os.getenv("LLM_PROVIDER", "groq")

        if self.provider == "groq":
            self._init_groq()
        elif self.provider == "anthropic":
            self._init_anthropic()
        else:
            raise ValueError(f"Неизвестный провайдер: {self.provider}")

        log_info(f"LLMProvider инициализирован с провайдером: {self.provider}")

    def _init_groq(self):
        """Инициализировать GROQ клиента."""
        try:
            from groq import Groq
        except ImportError:
            raise ImportError(
                "groq не установлен. Установите через: pip install groq"
            )

        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY не найден в .env файле")

        self.client = Groq(api_key=api_key)
        self.model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        log_debug(f"GROQ инициализирован с моделью: {self.model}")

    def _init_anthropic(self):
        """Инициализировать Anthropic клиента."""
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError(
                "anthropic не установлен. Установите через: pip install anthropic"
            )

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY не найден в .env файле")

        self.client = Anthropic(api_key=api_key)
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")
        log_debug(f"Anthropic инициализирован с моделью: {self.model}")

    def generate(self, prompt: str, max_tokens: int = 1000) -> str:
        """
        Генерировать текст через выбранный провайдер.

        Args:
            prompt: Текст промпта
            max_tokens: Максимальное количество токенов в ответе

        Returns:
            Сгенерированный текст
        """
        try:
            if self.provider == "groq":
                return self._generate_groq(prompt, max_tokens)
            elif self.provider == "anthropic":
                return self._generate_anthropic(prompt, max_tokens)
        except Exception as e:
            log_error(f"Ошибка при генерации через {self.provider}", e)
            raise

    def _generate_groq(self, prompt: str, max_tokens: int) -> str:
        """Генерировать через GROQ API."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=max_tokens,
            temperature=0.7,
        )

        return response.choices[0].message.content

    def _generate_anthropic(self, prompt: str, max_tokens: int) -> str:
        """Генерировать через Anthropic API."""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
        )

        return response.content[0].text
