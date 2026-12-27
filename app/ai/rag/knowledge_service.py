from __future__ import annotations

import asyncio
from typing import Any

from app.infrastructure.vector_store.chroma_store import ChromaVectorStore


class KnowledgeService:
    """Async-safe RAG knowledge and semantic question retrieval facade."""

    def __init__(self, vector_store: ChromaVectorStore) -> None:
        self._store = vector_store

    async def ingest_knowledge(
        self,
        document_id: str,
        text: str,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        return await asyncio.to_thread(self._store.ingest_knowledge, document_id, text, metadata)

    async def retrieve_knowledge(
        self,
        query: str,
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        return await asyncio.to_thread(self._store.retrieve_knowledge, query, top_k)

    async def find_similar_questions(
        self,
        query: str,
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        return await asyncio.to_thread(self._store.find_similar_questions, query, top_k)

    async def save_question_example(
        self,
        question_id: str,
        question: str,
        structured_query: dict[str, Any],
    ) -> None:
        await asyncio.to_thread(
            self._store.save_question_example,
            question_id,
            question,
            structured_query,
        )
