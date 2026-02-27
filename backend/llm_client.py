from dataclasses import dataclass
from typing import Optional, List, Dict


# Системный промпт для всех моделей одинаковый
SYSTEM_PROMPT = """Ты православный духовный помощник. Твоя задача — отвечать на вопросы пользователя, опираясь исключительно на предоставленные стихи из Библии.

Правила:
1. Отвечай только на основе предоставленных стихов — не добавляй информацию от себя
2. Всегда указывай источник цитаты (например: Матфей 6:14)
3. Отвечай на русском языке
4. Если предоставленные стихи не отвечают на вопрос — честно скажи об этом
5. Будь краток, тёпл и уважителен"""


def build_user_message(question: str, verses: List[Dict]) -> str:
    """Формирует сообщение с вопросом и найденными стихами"""
    context = "\n".join(
        f"{v['source']}: {v['text']}"
        for v in verses
    )
    return f"""Стихи из Библии:
{context}

Вопрос пользователя: {question}"""


@dataclass
class LLMConfig:
    provider: str                  # "claude" | "gemini" | "groq" | "ollama"
    api_key: Optional[str] = None  # не нужен для ollama
    model_name: Optional[str] = None  # если None — используется модель по умолчанию


# Модели по умолчанию для каждого провайдера
DEFAULT_MODELS = {
    "claude": "claude-haiku-4-5-20251001",
    "gemini": "gemini-1.5-flash",
    "groq": "llama-3.1-8b-instant",
    "ollama": "llama3.2",
}


class LLMClient:
    def __init__(self, config: LLMConfig):
        self.config = config
        self.model = config.model_name or DEFAULT_MODELS.get(config.provider)

        if not self.model:
            raise ValueError(f"Неизвестный провайдер: {config.provider}")

    def generate(self, question: str, verses: List[Dict]) -> str:
        """
        Генерирует ответ на вопрос на основе стихов.
        Роутит запрос к нужному провайдеру.
        """
        user_message = build_user_message(question, verses)

        if self.config.provider == "claude":
            return self._claude(user_message)
        elif self.config.provider == "gemini":
            return self._gemini(user_message)
        elif self.config.provider == "groq":
            return self._groq(user_message)
        elif self.config.provider == "ollama":
            return self._ollama(user_message)
        else:
            raise ValueError(f"Неизвестный провайдер: {self.config.provider}")

    # --- Провайдеры ---

    def _claude(self, user_message: str) -> str:
        """Anthropic Claude API"""
        try:
            import anthropic
        except ImportError:
            raise ImportError("Установи: pip install anthropic")

        if not self.config.api_key:
            raise ValueError("Для Claude нужен api_key")

        client = anthropic.Anthropic(api_key=self.config.api_key)
        response = client.messages.create(
            model=self.model,
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        return response.content[0].text

    def _gemini(self, user_message: str) -> str:
        """Google Gemini API"""
        try:
            import google.generativeai as genai
        except ImportError:
            raise ImportError("Установи: pip install google-generativeai")

        if not self.config.api_key:
            raise ValueError("Для Gemini нужен api_key")

        genai.configure(api_key=self.config.api_key)
        model = genai.GenerativeModel(
            model_name=self.model,
            system_instruction=SYSTEM_PROMPT,
        )
        response = model.generate_content(user_message)
        return response.text

    def _groq(self, user_message: str) -> str:
        """Groq API — очень быстрый, есть бесплатный tier"""
        try:
            from groq import Groq
        except ImportError:
            raise ImportError("Установи: pip install groq")

        if not self.config.api_key:
            raise ValueError("Для Groq нужен api_key")

        client = Groq(api_key=self.config.api_key)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            max_tokens=1000,
        )
        return response.choices[0].message.content

    def _ollama(self, user_message: str) -> str:
        import httpx
        response = httpx.post(
        "http://localhost:11434/api/chat",
            json={
                "model": 'mistral',
                "messages": [
                   {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                "stream": False,
        },
        timeout=120,
        )
        return response.json()["message"]["content"]

from dataclasses import dataclass
from typing import Optional, List, Dict


# Системный промпт для всех моделей одинаковый
SYSTEM_PROMPT = """Ты православный духовный помощник. Твоя задача — отвечать на вопросы пользователя, опираясь исключительно на предоставленные стихи из Библии.

Правила:
1. Отвечай только на основе предоставленных стихов — не добавляй информацию от себя
2. Всегда указывай источник цитаты (например: Матфей 6:14)
3. Отвечай на русском языке
4. Если предоставленные стихи не отвечают на вопрос — честно скажи об этом
5. Будь краток, тёпл и уважителен"""


def build_user_message(question: str, verses: List[Dict]) -> str:
    """Формирует сообщение с вопросом и найденными стихами"""
    context = "\n".join([
        f"{v['source']}: {v['text']}"
        for v in verses
    ])
    return f"""Стихи из Библии:
{context}

Вопрос пользователя: {question}"""


@dataclass
class LLMConfig:
    provider: str                  # "claude" | "gemini" | "groq" | "ollama"
    api_key: Optional[str] = None  # не нужен для ollama
    model_name: Optional[str] = None  # если None — используется модель по умолчанию


# Модели по умолчанию для каждого провайдера
DEFAULT_MODELS = {
    "claude": "claude-haiku-4-5-20251001", 
    "gemini": "gemini-1.5-flash",
    "groq":   "llama-3.1-8b-instant",
    "ollama": "llama3.2",
}


class LLMClient:
    def __init__(self, config: LLMConfig):
        self.config = config
        self.model = config.model_name or DEFAULT_MODELS.get(config.provider)

        if not self.model:
            raise ValueError(f"Неизвестный провайдер: {config.provider}")

    def generate(self, question: str, verses: List[Dict]) -> str:
        """
        Генерирует ответ на вопрос на основе стихов.
        Роутит запрос к нужному провайдеру.
        """
        user_message = build_user_message(question, verses)

        if self.config.provider == "claude":
            return self._claude(user_message)
        elif self.config.provider == "gemini":
            return self._gemini(user_message)
        elif self.config.provider == "groq":
            return self._groq(user_message)
        elif self.config.provider == "ollama":
            return self._ollama(user_message)
        else:
            raise ValueError(f"Неизвестный провайдер: {self.config.provider}")

    # --- Провайдеры ---

    def _claude(self, user_message: str) -> str:
        """Anthropic Claude API"""
        try:
            import anthropic
        except ImportError:
            raise ImportError("Установи: pip install anthropic")

        if not self.config.api_key:
            raise ValueError("Для Claude нужен api_key")

        client = anthropic.Anthropic(api_key=self.config.api_key)
        response = client.messages.create(
            model=self.model,
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        return response.content[0].text

    def _gemini(self, user_message: str) -> str:
        """Google Gemini API"""
        try:
            import google.generativeai as genai
        except ImportError:
            raise ImportError("Установи: pip install google-generativeai")

        if not self.config.api_key:
            raise ValueError("Для Gemini нужен api_key")

        genai.configure(api_key=self.config.api_key)
        model = genai.GenerativeModel(
            model_name=self.model,
            system_instruction=SYSTEM_PROMPT,
        )
        response = model.generate_content(user_message)
        return response.text

    def _groq(self, user_message: str) -> str:
        """Groq API — очень быстрый, есть бесплатный tier"""
        try:
            from groq import Groq
        except ImportError:
            raise ImportError("Установи: pip install groq")

        if not self.config.api_key:
            raise ValueError("Для Groq нужен api_key")

        client = Groq(api_key=self.config.api_key)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            max_tokens=1000,
        )
        return response.choices[0].message.content

    def _ollama(self, user_message: str) -> str:
        import httpx
        response = httpx.post(
            "http://localhost:11434/api/chat",
            json={
                "model": 'mistral',
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                "stream": False,
            },
            timeout=120,
        )
        return response.json()["message"]["content"]