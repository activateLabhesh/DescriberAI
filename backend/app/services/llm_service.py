from functools import lru_cache

import google.generativeai as genai
from openai import OpenAI

from ..config import get_settings


class LLMService:
    def __init__(self) -> None:
        self.settings = get_settings()
        provider = self.settings.llm_provider.lower()

        if provider == "openai":
            if not self.settings.openai_api_key:
                raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
            self.client = OpenAI(api_key=self.settings.openai_api_key)
        elif provider == "gemini":
            if not self.settings.gemini_api_key:
                raise ValueError("GEMINI_API_KEY is required when LLM_PROVIDER=gemini")
            genai.configure(api_key=self.settings.gemini_api_key)
            self.client = genai.GenerativeModel(model_name=self.settings.gemini_chat_model)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.settings.llm_provider}")

    def answer(self, prompt: str) -> str:
        if self.settings.llm_provider.lower() == "openai":
            response = self.client.chat.completions.create(
                model=self.settings.openai_chat_model,
                temperature=0,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.choices[0].message.content or "No answer returned."

        response = self.client.generate_content(prompt)
        return response.text or "No answer returned."


@lru_cache
def get_llm_service() -> LLMService:
    return LLMService()
