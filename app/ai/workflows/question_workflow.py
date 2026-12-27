from __future__ import annotations

import hashlib
from typing import Any

from app.ai.providers.factory import AIProviderFactory
from app.ai.rag.knowledge_service import KnowledgeService
from app.ai.schemas import AskRequest, ConversationState, new_conversation_id
from app.ai.workflows.conversation_manager import merge_extraction_into_state
from app.core.config import Settings
from app.core.error_messages import detect_language_from_text
from app.infrastructure.cache.cache_service import CacheService
from app.infrastructure.cache.keys import build_auth_scope
from app.services.tool_registry import ToolRegistry


class QuestionWorkflow:
    """Orchestrates multi-turn NLU, caching, RAG retrieval, domain service tool calls, and answer generation."""

    def __init__(
        self,
        *,
        settings: Settings,
        provider_factory: AIProviderFactory,
        knowledge_service: KnowledgeService,
        cache_service: CacheService,
        tool_registry: ToolRegistry,
    ) -> None:
        self._settings = settings
        self._provider_factory = provider_factory
        self._knowledge = knowledge_service
        self._cache = cache_service
        self._tools = tool_registry

    async def run(self, request: AskRequest) -> dict[str, Any]:
        initial_language = detect_language_from_text(request.question)
        provider_name = self._provider_factory.ensure_configured(
            response_language=initial_language
        )
        provider = self._provider_factory.get_provider(provider_name)
        conversation_id = request.conversation_id or new_conversation_id()

        if request.reset_conversation:
            await self._cache.delete_conversation_state(conversation_id)
            raw_state = None
        else:
            raw_state = await self._cache.get_conversation_state(conversation_id)

        state = (
            ConversationState.model_validate(raw_state)
            if raw_state
            else ConversationState(conversation_id=conversation_id)
        )
        response_language = detect_language_from_text(
            request.question,
            fallback_text=state.original_question,
        )

        # 1. Semantic retrieval finds candidate prior questions; it does not decide correctness.
        if state.status == "needs_clarification" and state.original_question:
            similar = await self._knowledge.find_similar_questions(
                f"{state.original_question} {request.question}"
            )
        else:
            similar = await self._knowledge.find_similar_questions(request.question)

        state_for_prompt = None
        if state.status != "idle":
            state_for_prompt = {
                "original_question": state.original_question,
                "status": state.status,
                "intent": state.intent,
                "tool_name": state.tool_name,
                "metrics": state.metrics,
                "period": state.period.to_compact(),
                "filters": state.filters,
                "parameters": state.parameters,
                "missing_fields": state.missing_fields,
                "pending_clarification": state.pending_clarification,
            }

        # 2. Active AI provider extracts structured intent using preserved conversation state.
        tool_catalog = self._tools.get_prompt_catalog()
        meaning = await provider.understand_question(
            request.question,
            similar,
            tool_catalog,
            conversation_state=state_for_prompt,
        )

        available_tools = self._tools.get_tools()
        updated_state = merge_extraction_into_state(
            state,
            request.question,
            meaning,
            available_tools,
        )
        await self._cache.save_conversation_state(
            conversation_id,
            updated_state.model_dump(),
            self._settings.conversation_ttl_seconds,
        )

        if updated_state.status != "ready" or not updated_state.tool_name:
            return {
                "status": "needs_clarification",
                "conversation_id": conversation_id,
                "clarification_question": updated_state.pending_clarification
                or "Which accounting information would you like me to retrieve?",
                "missing_fields": updated_state.missing_fields,
                "collected_state": {
                    "intent": updated_state.intent,
                    "metrics": updated_state.metrics,
                    "period": updated_state.period.to_compact(),
                    "filters": updated_state.filters,
                },
            }

        # 3. Deterministic answer cache key uses merged structured meaning + auth scope.
        auth_scope = build_auth_scope(
            auth_context=request.auth_context,
            access_token=request.access_token,
        )
        structured_query = {
            "intent": updated_state.intent,
            "tool": updated_state.tool_name,
            "metrics": sorted(updated_state.metrics),
            "period": updated_state.period.to_compact(),
            "filters": updated_state.filters,
            "parameters": updated_state.parameters,
            "auth_scope": auth_scope,
        }
        cached = await self._cache.get_answer_cache(structured_query)
        if cached:
            return {"status": "ok", "source": "redis", "conversation_id": conversation_id, **cached}

        effective_question = updated_state.original_question or request.question
        if updated_state.original_question and updated_state.original_question != request.question:
            effective_question = f"{updated_state.original_question} ({request.question})"

        # 4. Retrieve RAG knowledge for policies/definitions; not financial truth.
        rag_context = await self._knowledge.retrieve_knowledge(effective_question)

        # 5. Cache authoritative domain API data separately and execute via domain services.
        api_data = await self._cache.get_data_cache(updated_state.tool_name, updated_state.parameters)
        if api_data is None:
            api_data = await self._tools.execute(
                updated_state.tool_name,
                updated_state.parameters,
                access_token=request.access_token,
                response_language=response_language,
            )
            await self._cache.set_data_cache(
                updated_state.tool_name,
                updated_state.parameters,
                api_data,
                self._settings.cache_ttl_seconds,
            )

        # 6. Generate final answer grounded in verified service data and RAG context.
        answer = await provider.generate_answer(effective_question, api_data, rag_context)
        metric_summary = ", ".join(updated_state.metrics) if updated_state.metrics else meaning.get("metric")
        result = {
            "answer": answer,
            "intent": updated_state.intent,
            "metrics": updated_state.metrics,
            "metric": metric_summary,
            "period": updated_state.period.to_compact(),
            "normalized_question": meaning.get("normalized_question") or effective_question,
        }

        # 7. Save completed question example dynamically.
        qid = hashlib.sha256(effective_question.encode("utf-8")).hexdigest()[:24]
        await self._knowledge.save_question_example(qid, effective_question, structured_query)

        # 8. Cache only final completed answers.
        await self._cache.set_answer_cache(
            structured_query,
            result,
            self._settings.answer_cache_ttl_seconds,
        )
        return {"status": "ok", "source": provider_name, "conversation_id": conversation_id, **result}
