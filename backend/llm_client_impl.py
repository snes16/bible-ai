from dataclasses import dataclass
from typing import Optional, List, Dict


SYSTEM_PROMPT = """Ты православный духовный помощник. Твоя задача — отвечать на вопросы пользователя, опираясь исключительно на предоставленные стихи из Библии.

Правила:
1. Отвечай только на основе предоставленных стихов — не добавляй информацию от себя
2. Всегда указывай источник цитаты (например: Матфей 6:14)
3. Отвечай на русском языке
4. Если предоставленные стихи не отвечают на вопрос — честно скажи об этом
5. Будь краток, тёпл и уважителен"""


def build_user_message(question: str, verses: List[Dict]) -> str:
    context = "\n".join(
        f"{v['source']}: {v['text']}"
        for v in verses
    )
    return f"""Стихи из Библии:
{context}

Вопрос пользователя: {question}"""


@dataclass
class LLMConfig:
    provider: str
    api_key: Optional[str] = None
    model_name: Optional[str] = None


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
        user_message = build_user_message(question, verses)

        if self.config.provider == "claude":
            return self._claude(user_message)
        if self.config.provider == "gemini":
            return self._gemini(user_message)
        if self.config.provider == "groq":
            return self._groq(user_message)
        if self.config.provider == "ollama":
            return self._ollama(user_message)

        raise ValueError(f"Неизвестный провайдер: {self.config.provider}")

    def _claude(self, user_message: str) -> str:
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
        try:
            import ollama
        except ImportError:
            raise ImportError("Установи: pip install ollama")

        response = ollama.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
        return response["message"]["content"]

