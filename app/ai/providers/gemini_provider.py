from __future__ import annotations

import re
from typing import Any

from app.ai.prompts.answer import ANSWER_SYSTEM_PROMPT, build_answer_user_prompt
from app.ai.prompts.understand import build_understand_prompt
from app.ai.json_parser import parse_model_json


class GeminiProvider:
    """Google Gemini implementation of the AIProvider contract."""

    name = "gemini"

    def __init__(self, *, api_key: str, model: str) -> None:
        self._api_key = api_key
        self._model = model
        self._client: Any = None

    def get_client(self) -> Any:
        if self._client is None:
            if not self._api_key:
                raise RuntimeError("GEMINI_API_KEY is not configured")
            from google import genai

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def _get_model_name(self) -> str:
        model = (self._model or "").strip()
        if not model:
            raise RuntimeError("GEMINI_MODEL is not configured")
        if " " in model:
            model = re.sub(r"\s+", "-", model.lower())
        return model

    async def understand_question(
        self,
        question: str,
        similar_questions: list[dict[str, Any]],
        tool_catalog: dict[str, dict[str, Any]],
        conversation_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        from google.genai import types

        prompt = build_understand_prompt(
            question=question,
            similar_questions=similar_questions,
            catalog=tool_catalog,
            conversation_state=conversation_state,
        )
        config = types.GenerateContentConfig(
            max_output_tokens=1024,
            temperature=0.0,
            response_mime_type="application/json",
        )
        client = self.get_client()
        model_name = self._get_model_name()
        response = await client.aio.models.generate_content(
            model=model_name,
            contents=prompt,
            config=config,
        )

        try:
            result = parse_model_json(response.text or "")
        except ValueError:
            retry_prompt = (
                f"{prompt}\n\nIMPORTANT: Return strictly valid RFC 8259 JSON with double-quoted "
                "property names and no trailing commas or comments."
            )
            retry_response = await client.aio.models.generate_content(
                model=model_name,
                contents=retry_prompt,
                config=config,
            )
            result = parse_model_json(retry_response.text or "")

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
        from google.genai import types

        user_prompt = build_answer_user_prompt(question, api_data, rag_context)
        response = await self.get_client().aio.models.generate_content(
            model=self._get_model_name(),
            contents=user_prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=1200,
                system_instruction=ANSWER_SYSTEM_PROMPT,
            ),
        )
        return response.text or ""
