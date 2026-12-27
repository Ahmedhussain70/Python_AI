from __future__ import annotations

from typing import Any

from app.infrastructure.vector_store.embedding import EmbeddingService

DEFAULT_COLLECTION_NAME = "accounting_knowledge_and_questions"


def chunk_text(text: str, size: int = 180, overlap: int = 30) -> list[str]:
    words = text.split()
    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = max(end - overlap, start + 1)
    return chunks


class ChromaVectorStore:
    """Persistent ChromaDB vector store backed by SQLite (storage/chroma/chroma.sqlite3)."""

    def __init__(
        self,
        chroma_path: str,
        embedding_service: EmbeddingService,
        *,
        default_top_k: int = 5,
        collection_name: str = DEFAULT_COLLECTION_NAME,
    ) -> None:
        self._chroma_path = chroma_path
        self._embedding = embedding_service
        self._default_top_k = default_top_k
        self._collection_name = collection_name
        self._client: Any = None
        self._collection: Any = None

    def get_collection(self) -> Any:
        if self._collection is None:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            self._client = chromadb.PersistentClient(
                path=self._chroma_path,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            self._collection = self._client.get_or_create_collection(
                name=self._collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def ingest_knowledge(self, document_id: str, text: str, metadata: dict[str, Any]) -> dict[str, Any]:
        col = self.get_collection()
        old = col.get(where={"document_id": document_id})
        if old["ids"]:
            col.delete(ids=old["ids"])
        chunks = chunk_text(text)
        ids = [f"knowledge:{document_id}:{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "kind": "knowledge",
                "document_id": document_id,
                "chunk_index": i,
                **{k: v for k, v in metadata.items() if isinstance(v, (str, int, float, bool))},
            }
            for i in range(len(chunks))
        ]
        col.add(
            ids=ids,
            documents=chunks,
            embeddings=[self._embedding.embed_text(c) for c in chunks],
            metadatas=metadatas,
        )
        return {"document_id": document_id, "chunks_added": len(chunks)}

    def save_question_example(
        self,
        question_id: str,
        question: str,
        structured_query: dict[str, Any],
    ) -> None:
        col = self.get_collection()
        period_val = structured_query.get("period")
        if isinstance(period_val, dict):
            period_str = f"{period_val.get('start_date', '')}..{period_val.get('end_date', '')}".strip(".")
        else:
            period_str = str(period_val or "")
        metrics_val = structured_query.get("metrics") or []
        metrics_str = ",".join(str(m) for m in metrics_val) if isinstance(metrics_val, list) else str(metrics_val)
        metric_str = str(structured_query.get("metric") or metrics_str)

        col.upsert(
            ids=[f"question:{question_id}"],
            documents=[question],
            embeddings=[self._embedding.embed_text(question)],
            metadatas=[
                {
                    "kind": "question",
                    "question_id": question_id,
                    "intent": str(structured_query.get("intent", "")),
                    "period": period_str,
                    "metric": metric_str,
                    "metrics": metrics_str,
                }
            ],
        )

    def retrieve_knowledge(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        col = self.get_collection()
        total = col.count()
        if total == 0:
            return []
        result = col.query(
            query_embeddings=[self._embedding.embed_text(query)],
            n_results=min(top_k or self._default_top_k, total),
            where={"kind": "knowledge"},
            include=["documents", "metadatas", "distances"],
        )
        return self._format_hits(result)

    def find_similar_questions(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        col = self.get_collection()
        total = col.count()
        if total == 0:
            return []
        result = col.query(
            query_embeddings=[self._embedding.embed_text(query)],
            n_results=min(top_k or self._default_top_k, total),
            where={"kind": "question"},
            include=["documents", "metadatas", "distances"],
        )
        return self._format_hits(result)

    @staticmethod
    def _format_hits(result: dict[str, Any]) -> list[dict[str, Any]]:
        hits: list[dict[str, Any]] = []
        docs = result.get("documents") or [[]]
        if docs and docs[0]:
            for doc, meta, distance in zip(
                docs[0], result["metadatas"][0], result["distances"][0]
            ):
                hits.append(
                    {
                        "text": doc,
                        "metadata": meta,
                        "distance": float(distance),
                        "similarity": 1.0 - float(distance),
                    }
                )
        return hits
