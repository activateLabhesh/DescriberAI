import json
from pathlib import Path

import faiss
import numpy as np

from ..config import get_settings


class VectorStore:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _document_dir(self, document_id: str) -> Path:
        return self.settings.faiss_path / document_id

    def save(self, document_id: str, embeddings: list[list[float]], metadata: list[dict]) -> None:
        vectors = np.array(embeddings, dtype="float32")
        if vectors.size == 0:
            raise ValueError("No embeddings generated for document")

        faiss.normalize_L2(vectors)
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)

        document_dir = self._document_dir(document_id)
        document_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(index, str(document_dir / "index.faiss"))
        (document_dir / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")

    def search(self, document_id: str, query_embedding: list[float], top_k: int, fetch_k: int) -> list[dict]:
        document_dir = self._document_dir(document_id)
        index_path = document_dir / "index.faiss"
        metadata_path = document_dir / "metadata.json"

        if not index_path.exists() or not metadata_path.exists():
            raise FileNotFoundError("Document index not found")

        index = faiss.read_index(str(index_path))
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        query_vector = np.array([query_embedding], dtype="float32")
        faiss.normalize_L2(query_vector)
        fetch_count = max(top_k, fetch_k)
        _, indices = index.search(query_vector, fetch_count)

        candidate_indices = [int(idx) for idx in indices[0] if idx != -1]
        if not candidate_indices:
            return []

        candidate_vectors = np.array([index.reconstruct(idx) for idx in candidate_indices], dtype="float32")
        selected_positions = self._max_marginal_relevance(
            query_vector=query_vector[0],
            candidate_vectors=candidate_vectors,
            top_k=min(top_k, len(candidate_indices)),
            lambda_mult=self.settings.mmr_lambda,
        )

        results: list[dict] = []
        for position in selected_positions:
            idx = candidate_indices[position]
            if idx == -1:
                continue
            results.append(metadata[idx])
        return results

    def _max_marginal_relevance(
        self,
        query_vector: np.ndarray,
        candidate_vectors: np.ndarray,
        top_k: int,
        lambda_mult: float,
    ) -> list[int]:
        if top_k <= 0 or len(candidate_vectors) == 0:
            return []

        similarities_to_query = candidate_vectors @ query_vector
        selected: list[int] = [int(np.argmax(similarities_to_query))]
        remaining = {idx for idx in range(len(candidate_vectors)) if idx != selected[0]}

        while remaining and len(selected) < top_k:
            best_idx = -1
            best_score = float("-inf")
            for idx in remaining:
                similarity_to_query = similarities_to_query[idx]
                diversity_penalty = max(float(candidate_vectors[idx] @ candidate_vectors[selected_idx]) for selected_idx in selected)
                score = lambda_mult * float(similarity_to_query) - (1 - lambda_mult) * diversity_penalty
                if score > best_score:
                    best_score = score
                    best_idx = idx

            selected.append(best_idx)
            remaining.remove(best_idx)

        return selected
