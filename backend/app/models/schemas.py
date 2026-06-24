from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Citation(BaseModel):
    page: int
    chunk: int
    section: str | None = None
    excerpt: str


class UploadResponse(BaseModel):
    document_id: str
    pages: int
    chunks: int
    status: str


class ChatRequest(BaseModel):
    document_id: str = Field(min_length=1)
    question: str = Field(min_length=3)


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]


class DocumentResponse(BaseModel):
    id: str
    filename: str
    page_count: int
    chunk_count: int
    status: str
    error_message: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
