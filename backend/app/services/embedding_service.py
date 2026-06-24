from functools import lru_cache

import google.generativeai as genai
from openai import OpenAI

from ..config import get_settings


class EmbeddingService:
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
            self.client = genai
        else:
            raise ValueError(f"Unsupported LLM provider: {self.settings.llm_provider}")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if self.settings.llm_provider.lower() == "openai":
            response = self.client.embeddings.create(model=self.settings.openai_embedding_model, input=texts)
            return [item.embedding for item in response.data]

        return [
            self.client.embed_content(
                model=self.settings.gemini_embedding_model,
                content=text,
                task_type="retrieval_document",
            )["embedding"]
            for text in texts
        ]

    def embed_query(self, text: str) -> list[float]:
        if self.settings.llm_provider.lower() == "openai":
            response = self.client.embeddings.create(model=self.settings.openai_embedding_model, input=text)
            return response.data[0].embedding

        return self.client.embed_content(
            model=self.settings.gemini_embedding_model,
            content=text,
            task_type="retrieval_query",
        )["embedding"]


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()
