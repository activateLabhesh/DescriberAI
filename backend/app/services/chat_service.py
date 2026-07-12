from fastapi import HTTPException
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models.db import Document
from ..models.schemas import ChatResponse, Citation
from .embedding_service import get_embedding_service
from .llm_service import get_llm_service
from .vector_store import VectorStore


SYSTEM_PROMPT = """You are an AI research assistant.

Use ONLY the supplied context to answer the user's question.
Do not use outside knowledge.

If the answer cannot be found in the provided context, reply with exactly:
I couldn't find that information in the uploaded document.

When answering:
- Be concise and specific.
- Explain concepts clearly.
- Use bullet points when helpful.
- Quote important definitions when they appear in the context.
- Cite factual claims inline using [Page X, Chunk Y].
"""


RAG_PROMPT = PromptTemplate.from_template(
    """{system_prompt}
Document: {document_name}

Context:

{context}

Question: {question}

Answer using only the context above. If the context is insufficient, return the fallback sentence exactly as written in the instructions."""
)


class ChatService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.vector_store = VectorStore()
        self.rag_chain = (
            RAG_PROMPT
            | RunnableLambda(lambda prompt: get_llm_service().answer(prompt.to_string()))
            | StrOutputParser()
        )

    def answer_question(self, db: Session, document_id: str, question: str) -> ChatResponse:
        document = db.scalar(select(Document).where(Document.id == document_id))
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        if document.status != "indexed":
            raise HTTPException(status_code=400, detail=f"Document is not ready for chat: {document.status}")

        query_embedding = get_embedding_service().embed_query(question)
        results = self.vector_store.search(
            document_id=document_id,
            query_embedding=query_embedding,
            top_k=self.settings.top_k,
            fetch_k=self.settings.fetch_k,
        )
        if not results:
            raise HTTPException(status_code=404, detail="No relevant context found for this document")

        context_sections = []
        citations: list[Citation] = []
        for result in results:
            excerpt = result["text"][:220].strip()
            citations.append(
                Citation(
                    page=result["page"],
                    chunk=result["chunk"],
                    section=result.get("section"),
                    excerpt=excerpt,
                )
            )
            section_label = f" | Section {result['section']}" if result.get("section") else ""
            context_sections.append(f"[Page {result['page']} | Chunk {result['chunk']}{section_label}]\n{result['text']}")

        context_text = "\n\n".join(context_sections)

        answer = self.rag_chain.invoke(
            {
                "system_prompt": SYSTEM_PROMPT,
                "document_name": document.filename,
                "context": context_text,
                "question": question,
            }
        )
        return ChatResponse(answer=answer, citations=citations)
