from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Research Assistant API"
    llm_provider: str = Field(default="openai", alias="LLM_PROVIDER")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    openai_chat_model: str = Field(default="gpt-4o-mini", alias="OPENAI_CHAT_MODEL")
    openai_embedding_model: str = Field(default="text-embedding-3-small", alias="OPENAI_EMBEDDING_MODEL")
    gemini_chat_model: str = Field(default="gemini-1.5-flash", alias="GEMINI_CHAT_MODEL")
    gemini_embedding_model: str = Field(default="models/text-embedding-004", alias="GEMINI_EMBEDDING_MODEL")
    chunk_size: int = Field(default=800, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=120, alias="CHUNK_OVERLAP")
    top_k: int = Field(default=5, alias="TOP_K")
    fetch_k: int = Field(default=15, alias="FETCH_K")
    mmr_lambda: float = Field(default=0.7, alias="MMR_LAMBDA")
    upload_dir: str = Field(default="backend/storage/uploads", alias="UPLOAD_DIR")
    faiss_dir: str = Field(default="backend/storage/faiss", alias="FAISS_DIR")
    database_url: str = Field(default="sqlite:///./backend/storage/app.db", alias="DATABASE_URL")
    backend_cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173", alias="BACKEND_CORS_ORIGINS")

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)

    @property
    def faiss_path(self) -> Path:
        return Path(self.faiss_dir)

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.faiss_path.mkdir(parents=True, exist_ok=True)
    return settings
