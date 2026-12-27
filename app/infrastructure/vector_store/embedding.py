from __future__ import annotations

from typing import Any


class EmbeddingService:
    """Lazy SentenceTransformer loader turning text into normalized embedding vectors."""

    def __init__(self, model_name: str) -> None:
        self._model_name = model_name
        self._model: Any = None

    def get_model(self) -> Any:
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._model_name)
        return self._model

    def embed_text(self, text: str) -> list[float]:
        return self.get_model().encode(text, normalize_embeddings=True).tolist()
