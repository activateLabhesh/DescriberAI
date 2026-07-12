import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models.db import Chunk, Document
from ..models.schemas import UploadResponse
from .embedding_service import get_embedding_service
from .pdf_service import PDFService
from .vector_store import VectorStore


class DocumentService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.pdf_service = PDFService()
        self.vector_store = VectorStore()

    def process_upload(self, db: Session, file: UploadFile) -> UploadResponse:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")

        document_id = str(uuid4())
        safe_name = Path(file.filename).name
        stored_path = self.settings.upload_path / f"{document_id}_{safe_name}"

        document = Document(
            id=document_id,
            filename=safe_name,
            stored_path=str(stored_path),
            status="processing",
        )
        db.add(document)
        db.commit()

        try:
            with stored_path.open("wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            pages = self.pdf_service.extract_pages(str(stored_path))
            if not pages:
                raise HTTPException(status_code=400, detail="No extractable text found in PDF")

            chunks = self.pdf_service.create_chunks(pages)
            if not chunks:
                raise HTTPException(status_code=400, detail="No chunks could be created from the PDF")

            texts = [chunk.page_content for chunk in chunks]
            embeddings = get_embedding_service().embed_documents(texts)

            db.query(Chunk).filter(Chunk.document_id == document_id).delete()
            db.add_all(
                [
                    Chunk(
                        document_id=document_id,
                        page_number=chunk.metadata["page_number"],
                        chunk_index=chunk.metadata["chunk_index"],
                        text=chunk.page_content,
                    )
                    for chunk in chunks
                ]
            )

            metadata = [
                {
                    "document_id": document_id,
                    "page": chunk.metadata["page_number"],
                    "chunk": chunk.metadata["chunk_index"],
                    "section": chunk.metadata.get("section"),
                    "text": chunk.page_content,
                }
                for chunk in chunks
            ]
            self.vector_store.save(document_id, embeddings, metadata)

            document.page_count = len(pages)
            document.chunk_count = len(chunks)
            document.status = "indexed"
            document.error_message = None
            db.commit()

            return UploadResponse(
                document_id=document_id,
                pages=document.page_count,
                chunks=document.chunk_count,
                status=document.status,
            )
        except HTTPException as exc:
            document.status = "failed"
            document.error_message = exc.detail
            db.commit()
            raise exc
        except Exception as exc:
            document.status = "failed"
            document.error_message = str(exc)
            db.commit()
            raise HTTPException(status_code=500, detail=f"Failed to process document: {exc}") from exc
        finally:
            file.file.close()
