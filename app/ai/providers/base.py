from __future__ import annotations

from typing import Any, Protocol


class AIProvider(Protocol):
    """Common contract implemented by Gemini, Claude, and future LLM providers."""

    name: str

    async def understand_question(
        self,
        question: str,
        similar_questions: list[dict[str, Any]],
        tool_catalog: dict[str, dict[str, Any]],
        conversation_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]: ...

    async def generate_answer(
        self,
        question: str,
        api_data: Any,
        rag_context: list[dict[str, Any]],
    ) -> str: ...
