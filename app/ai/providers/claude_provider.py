from __future__ import annotations

from typing import Any

from app.ai.prompts.answer import ANSWER_SYSTEM_PROMPT, build_answer_user_prompt
from app.ai.prompts.understand import build_understand_prompt
from app.ai.json_parser import parse_model_json


class ClaudeProvider:
    """Anthropic Claude implementation of the AIProvider contract."""

    name = "claude"

    def __init__(self, *, api_key: str, model: str) -> None:
        self._api_key = api_key
        self._model = model
        self._client: Any = None

    def get_client(self) -> Any:
        if self._client is None:
            if not self._api_key:
                raise RuntimeError("ANTHROPIC_API_KEY is not configured")
            from anthropic import AsyncAnthropic

            self._client = AsyncAnthropic(api_key=self._api_key)
        return self._client

    async def understand_question(
        self,
        question: str,
        similar_questions: list[dict[str, Any]],
        tool_catalog: dict[str, dict[str, Any]],
        conversation_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prompt = build_understand_prompt(
            question=question,
            similar_questions=similar_questions,
            catalog=tool_catalog,
            conversation_state=conversation_state,
        )
        client = self.get_client()
        response = await client.messages.create(
            model=self._model,
            max_tokens=900,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = "".join(b.text for b in response.content if getattr(b, "type", "") == "text")
        try:
            result = parse_model_json(raw)
        except ValueError:
            retry_prompt = (
                f"{prompt}\n\nIMPORTANT: Return strictly valid RFC 8259 JSON with double-quoted "
                "property names and no trailing commas or comments."
            )
            retry_response = await client.messages.create(
                model=self._model,
                max_tokens=900,
                messages=[{"role": "user", "content": retry_prompt}],
            )
            retry_raw = "".join(
                b.text for b in retry_response.content if getattr(b, "type", "") == "text"
            )
            result = parse_model_json(retry_raw)

        tool_name = result.get("tool_name")
        if tool_name is not None and tool_name not in tool_catalog:
            raise ValueError("Model selected an unconfigured tool")
        return result

    async def generate_answer(
        self,
        question: str,
        api_data: Any,
        rag_context: list[dict[str, Any]],
    ) -> str:
        user_prompt = build_answer_user_prompt(question, api_data, rag_context)
        response = await self.get_client().messages.create(
            model=self._model,
            max_tokens=1200,
            system=ANSWER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return "".join(b.text for b in response.content if getattr(b, "type", "") == "text")
