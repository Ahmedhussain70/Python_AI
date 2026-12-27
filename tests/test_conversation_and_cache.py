from __future__ import annotations

import json
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient

from app.ai.providers.claude_provider import ClaudeProvider
from app.ai.providers.factory import AIProviderFactory
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.schemas import AskRequest
from app.ai.json_parser import parse_model_json
from app.ai.workflows.normalizers import normalize_metrics, parse_period_from_text
from app.ai.workflows.question_workflow import QuestionWorkflow
from app.core.config import Settings
from app.core.app_container import build_container
from app.infrastructure.cache.cache_service import CacheService
from app.infrastructure.cache.keys import cache_key
from app.main import create_app


class FakeRedis:
    """In-memory async Redis stand-in verifying real cache key separation & TTL usage."""

    def __init__(self) -> None:
        self.store: dict[str, str] = {}
        self.ttls: dict[str, int] = {}

    async def get(self, key: str):
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None):
        self.store[key] = value
        if ex is not None:
            self.ttls[key] = ex
        return True

    async def delete(self, key: str):
        self.store.pop(key, None)
        self.ttls.pop(key, None)
        return 1

    async def incr(self, key: str) -> int:
        val = int(self.store.get(key, "1")) + 1
        self.store[key] = str(val)
        return val

    async def aclose(self):
        return None


class FakeRedisManager:
    def __init__(self, fake_redis: FakeRedis) -> None:
        self._redis = fake_redis

    async def startup(self) -> None:
        return None

    async def get_client(self) -> FakeRedis:
        return self._redis

    async def close(self) -> None:
        return None


class StubProvider:
    def __init__(self, name: str, understand_mock: AsyncMock, generate_mock: AsyncMock) -> None:
        self.name = name
        self._understand = understand_mock
        self._generate = generate_mock

    async def understand_question(
        self,
        question: str,
        similar_questions: list[dict],
        tool_catalog: dict,
        conversation_state: dict | None = None,
    ) -> dict:
        return await self._understand(
            question,
            similar_questions,
            tool_catalog,
            conversation_state=conversation_state,
        )

    async def generate_answer(self, question: str, api_data, rag_context: list[dict]) -> str:
        return await self._generate(question, api_data, rag_context)


class ConversationAndCacheTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.fake_redis = FakeRedis()
        self.redis_manager = FakeRedisManager(self.fake_redis)
        self.cache = CacheService(self.redis_manager)
        self.settings = Settings(
            _env_file=None,
            ai_provider="gemini",
            gemini_api_key="test-gemini-key",
            gemini_model="gemini-2.5-flash",
            anthropic_api_key="test-claude-key",
            claude_model="claude-sonnet-4-5",
            accounting_tools_json="{}",
        )
        self.container = build_container(self.settings)
        self.container.redis_manager = self.redis_manager
        self.container.cache_service = self.cache

        self.knowledge_mock = SimpleNamespace(
            find_similar_questions=AsyncMock(return_value=[]),
            retrieve_knowledge=AsyncMock(
                return_value=[{"text": "Net profit equals revenue minus COGS and operating expenses."}]
            ),
            save_question_example=AsyncMock(return_value=None),
            ingest_knowledge=AsyncMock(return_value={"document_id": "doc-1", "chunks_added": 1}),
        )
        self.container.knowledge_service = self.knowledge_mock

        self.mock_api = AsyncMock(
            return_value={"netRevenue": 250000, "operatingExpenses": 90000, "netProfit": 110000}
        )
        self.container.tool_registry.execute = self.mock_api

        self.provider_factory = AIProviderFactory(self.settings)
        self.container.ai_provider_factory = self.provider_factory

        self.workflow = QuestionWorkflow(
            settings=self.settings,
            provider_factory=self.provider_factory,
            knowledge_service=self.knowledge_mock,
            cache_service=self.cache,
            tool_registry=self.container.tool_registry,
        )
        self.container.question_workflow = self.workflow

    def _use_stub_provider(
        self,
        name: str,
        understand_mock: AsyncMock,
        generate_mock: AsyncMock | None = None,
    ) -> None:
        self.provider_factory.register_provider(
            name,
            StubProvider(name, understand_mock, generate_mock or AsyncMock(return_value="ok")),
        )

    async def test_1_complete_request_proceeds_without_clarification(self):
        mock_understand = AsyncMock(
            return_value={
                "status": "ready",
                "is_new_request": False,
                "intent": "financial_analysis",
                "tool_name": "get_income_statement",
                "metrics": ["total_revenue", "total_expenses", "net_profit"],
                "metric": "total_revenue, total_expenses, net_profit",
                "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                "parameters": {"from": "2026-05-01", "to": "2026-12-31"},
                "filters": {},
                "missing_fields": [],
                "clarification_question": None,
                "normalized_question": "Total revenue, expenses, and net profit from 2026-05-01 to 2026-12-31",
            }
        )
        mock_generate = AsyncMock(return_value="Revenue: 250,000; Expenses: 90,000; Net Profit: 110,000.")
        self._use_stub_provider("gemini", mock_understand, mock_generate)

        res = await self.workflow.run(
            AskRequest(
                question="Calculate the total revenue, total expenses, and net profit from May 2026 to December 2026.",
                conversation_id="conv-test-1",
            )
        )

        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["source"], "gemini")
        self.assertEqual(res["metrics"], ["total_revenue", "total_expenses", "net_profit"])
        self.assertEqual(res["period"]["start_date"], "2026-05-01")
        self.assertEqual(res["period"]["end_date"], "2026-12-31")
        self.mock_api.assert_awaited_once_with(
            "get_income_statement",
            {"from": "2026-05-01", "to": "2026-12-31"},
            access_token=None,
            response_language="en",
        )

    async def test_2_missing_period_asks_once_for_period(self):
        mock_understand = AsyncMock(
            return_value={
                "status": "clarification",
                "is_new_request": False,
                "intent": "financial_analysis",
                "tool_name": "get_income_statement",
                "metrics": ["total_revenue", "total_expenses", "net_profit"],
                "period": None,
                "parameters": {},
                "filters": {},
                "missing_fields": ["period"],
                "clarification_question": "What period would you like to calculate these metrics for?",
            }
        )
        self._use_stub_provider("gemini", mock_understand)

        res = await self.workflow.run(
            AskRequest(
                question="Calculate total revenue, total expenses, and net profit.",
                conversation_id="conv-test-2",
            )
        )

        self.assertEqual(res["status"], "needs_clarification")
        self.assertEqual(res["missing_fields"], ["period"])
        self.assertEqual(
            res["collected_state"]["metrics"],
            ["total_revenue", "total_expenses", "net_profit"],
        )
        answer_keys = [k for k in self.fake_redis.store if k.startswith("answer:")]
        self.assertEqual(answer_keys, [])

    async def test_3_answering_clarification_merges_period_and_proceeds(self):
        mock_understand = AsyncMock(
            side_effect=[
                {
                    "status": "clarification",
                    "intent": "financial_analysis",
                    "tool_name": "get_income_statement",
                    "metrics": ["total_revenue", "total_expenses", "net_profit"],
                    "period": None,
                    "missing_fields": ["period"],
                    "clarification_question": "What period would you like to calculate these metrics for?",
                },
                {
                    "status": "clarification",
                    "intent": None,
                    "tool_name": None,
                    "metrics": [],
                    "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                    "missing_fields": ["metric"],
                    "clarification_question": "What metric would you like to calculate?",
                },
            ]
        )
        mock_generate = AsyncMock(return_value="Merged result for May-Dec 2026.")
        self._use_stub_provider("gemini", mock_understand, mock_generate)

        turn1 = await self.workflow.run(
            AskRequest(
                question="Calculate total revenue, total expenses, and net profit.",
                conversation_id="conv-test-3",
            )
        )
        self.assertEqual(turn1["status"], "needs_clarification")

        turn2 = await self.workflow.run(
            AskRequest(
                question="From May 1, 2026, to December 31, 2026.",
                conversation_id="conv-test-3",
            )
        )

        self.assertEqual(turn2["status"], "ok")
        self.assertEqual(turn2["metrics"], ["total_revenue", "total_expenses", "net_profit"])
        self.assertEqual(turn2["period"]["start_date"], "2026-05-01")
        self.assertEqual(turn2["period"]["end_date"], "2026-12-31")
        second_call_state = mock_understand.call_args_list[1].kwargs["conversation_state"]
        self.assertEqual(
            second_call_state["metrics"],
            ["total_revenue", "total_expenses", "net_profit"],
        )
        self.mock_api.assert_awaited_once_with(
            "get_income_statement",
            {"from": "2026-05-01", "to": "2026-12-31"},
            access_token=None,
            response_language="en",
        )

    async def test_4_multiple_clarification_fields_preserves_first_answer(self):
        mock_understand = AsyncMock(
            side_effect=[
                {
                    "status": "clarification",
                    "intent": None,
                    "tool_name": None,
                    "metrics": [],
                    "period": None,
                    "missing_fields": ["metric", "period"],
                    "clarification_question": "Which accounting metric would you like to calculate?",
                },
                {
                    "status": "clarification",
                    "intent": "financial_analysis",
                    "tool_name": "get_income_statement",
                    "metrics": ["total_revenue", "net_profit"],
                    "period": None,
                    "missing_fields": ["period"],
                    "clarification_question": "What date range would you like?",
                },
                {
                    "status": "ready",
                    "intent": "financial_analysis",
                    "tool_name": "get_income_statement",
                    "metrics": ["total_revenue", "net_profit"],
                    "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                    "missing_fields": [],
                    "clarification_question": None,
                },
            ]
        )
        mock_generate = AsyncMock(return_value="Revenue and net profit calculated.")
        self._use_stub_provider("gemini", mock_understand, mock_generate)

        t1 = await self.workflow.run(
            AskRequest(question="Show my financial figures", conversation_id="conv-test-4")
        )
        self.assertEqual(t1["status"], "needs_clarification")

        t2 = await self.workflow.run(
            AskRequest(question="Total revenue and net profit", conversation_id="conv-test-4")
        )
        self.assertEqual(t2["status"], "needs_clarification")
        self.assertEqual(t2["missing_fields"], ["period"])
        self.assertEqual(t2["collected_state"]["metrics"], ["total_revenue", "net_profit"])

        t3 = await self.workflow.run(
            AskRequest(question="From May 2026 to December 2026", conversation_id="conv-test-4")
        )
        self.assertEqual(t3["status"], "ok")
        self.assertEqual(t3["metrics"], ["total_revenue", "net_profit"])
        self.assertEqual(t3["period"]["start_date"], "2026-05-01")
        self.assertEqual(t3["period"]["end_date"], "2026-12-31")

    async def test_5_redis_cache_returns_cached_answer_on_repeat(self):
        mock_understand = AsyncMock(
            return_value={
                "status": "ready",
                "intent": "financial_analysis",
                "tool_name": "get_income_statement",
                "metrics": ["total_revenue", "net_profit"],
                "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                "parameters": {"from": "2026-05-01", "to": "2026-12-31"},
                "filters": {},
                "missing_fields": [],
                "clarification_question": None,
            }
        )
        mock_generate = AsyncMock(return_value="Cached revenue & profit answer.")
        self._use_stub_provider("gemini", mock_understand, mock_generate)

        first = await self.workflow.run(
            AskRequest(
                question="Calculate revenue and net profit from May 2026 to December 2026",
                conversation_id="conv-test-5",
            )
        )
        self.assertEqual(first["status"], "ok")
        self.assertEqual(first["source"], "gemini")

        second = await self.workflow.run(
            AskRequest(
                question="Calculate revenue and net profit from May 2026 to December 2026",
                conversation_id="conv-test-5",
            )
        )
        self.assertEqual(second["status"], "ok")
        self.assertEqual(second["source"], "redis")
        self.assertEqual(second["answer"], "Cached revenue & profit answer.")
        self.assertEqual(mock_generate.await_count, 1)
        self.assertEqual(self.mock_api.await_count, 1)

        await self.cache.invalidate_accounting_cache()
        third = await self.workflow.run(
            AskRequest(
                question="Calculate revenue and net profit from May 2026 to December 2026",
                conversation_id="conv-test-5",
            )
        )
        self.assertEqual(third["source"], "gemini")
        self.assertEqual(mock_generate.await_count, 2)

    async def test_6_stale_clarification_cache_never_blocks_complete_request(self):
        structured_query = {
            "intent": "financial_analysis",
            "tool": "get_income_statement",
            "metrics": ["net_profit", "total_revenue"],
            "period": {"start_date": "2026-05-01", "end_date": "2026-12-31", "label": "2026-05-01..2026-12-31"},
            "filters": {},
            "parameters": {"from": "2026-05-01", "to": "2026-12-31"},
            "auth_scope": "anonymous",
        }
        stored = await self.cache.set_answer_cache(
            structured_query,
            {"status": "needs_clarification", "clarification_question": "What period?"},
            120,
        )
        self.assertFalse(stored)

        ver = await self.cache.get_cache_version()
        raw_key = cache_key(f"answer:v{ver}", structured_query)
        await self.fake_redis.set(
            raw_key,
            json.dumps({"status": "needs_clarification", "clarification_question": "What period?"}),
        )
        self.assertIsNone(await self.cache.get_answer_cache(structured_query))

        mock_understand = AsyncMock(
            return_value={
                "status": "ready",
                "intent": "financial_analysis",
                "tool_name": "get_income_statement",
                "metrics": ["total_revenue", "net_profit"],
                "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                "parameters": {"from": "2026-05-01", "to": "2026-12-31"},
                "missing_fields": [],
                "clarification_question": None,
            }
        )
        mock_generate = AsyncMock(return_value="Fresh complete answer.")
        self._use_stub_provider("gemini", mock_understand, mock_generate)

        res = await self.workflow.run(
            AskRequest(
                question="Calculate revenue and net profit from May 2026 to December 2026",
                conversation_id="conv-test-6",
            )
        )
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["answer"], "Fresh complete answer.")

    async def test_7_provider_switching_preserves_structured_context(self):
        gemini_provider = GeminiProvider(api_key="test-gemini-key", model="gemini-2.5-flash")
        gemini_mock = AsyncMock(
            return_value=SimpleNamespace(
                text=json.dumps(
                    {
                        "status": "clarification",
                        "is_new_request": False,
                        "intent": "financial_analysis",
                        "tool_name": "get_income_statement",
                        "metrics": ["total_revenue", "total_expenses", "net_profit"],
                        "period": None,
                        "missing_fields": ["period"],
                        "clarification_question": "What period would you like?",
                    }
                )
            )
        )
        gemini_provider._client = SimpleNamespace(
            aio=SimpleNamespace(models=SimpleNamespace(generate_content=gemini_mock))
        )

        claude_provider = ClaudeProvider(api_key="test-claude-key", model="claude-sonnet-4-5")
        claude_create_mock = AsyncMock(
            side_effect=[
                SimpleNamespace(
                    content=[
                        SimpleNamespace(
                            type="text",
                            text=json.dumps(
                                {
                                    "status": "ready",
                                    "is_new_request": False,
                                    "intent": "financial_analysis",
                                    "tool_name": "get_income_statement",
                                    "metrics": ["total_revenue", "total_expenses", "net_profit"],
                                    "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                                    "parameters": {"from": "2026-05-01", "to": "2026-12-31"},
                                    "missing_fields": [],
                                    "clarification_question": None,
                                }
                            ),
                        )
                    ]
                ),
                SimpleNamespace(
                    content=[
                        SimpleNamespace(
                            type="text",
                            text="Claude final answer preserving Gemini context.",
                        )
                    ]
                ),
            ]
        )
        claude_provider._client = SimpleNamespace(
            messages=SimpleNamespace(create=claude_create_mock)
        )

        self.provider_factory.register_provider("gemini", gemini_provider)
        self.provider_factory.register_provider("claude", claude_provider)

        # Turn 1 on Gemini
        self.settings.ai_provider = "gemini"
        t1 = await self.workflow.run(
            AskRequest(
                question="Calculate total revenue, total expenses, and net profit.",
                conversation_id="conv-test-7",
            )
        )
        self.assertEqual(t1["status"], "needs_clarification")

        # Turn 2 on Claude in same conversation
        self.settings.ai_provider = "claude"
        t2 = await self.workflow.run(
            AskRequest(
                question="From May 1, 2026 to December 31, 2026",
                conversation_id="conv-test-7",
            )
        )
        self.assertEqual(t2["status"], "ok")
        self.assertEqual(t2["source"], "claude")
        self.assertEqual(t2["metrics"], ["total_revenue", "total_expenses", "net_profit"])
        self.assertEqual(t2["period"]["start_date"], "2026-05-01")
        self.assertEqual(t2["period"]["end_date"], "2026-12-31")

        claude_prompt = claude_create_mock.call_args_list[0].kwargs["messages"][0]["content"]
        self.assertIn("total_revenue", claude_prompt)
        self.assertIn("net_profit", claude_prompt)

    async def test_8_user_changes_period_preserves_metrics(self):
        mock_understand = AsyncMock(
            side_effect=[
                {
                    "status": "ready",
                    "is_new_request": False,
                    "intent": "financial_analysis",
                    "tool_name": "get_income_statement",
                    "metrics": ["total_revenue", "total_expenses", "net_profit"],
                    "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                    "parameters": {"from": "2026-05-01", "to": "2026-12-31"},
                    "missing_fields": [],
                    "clarification_question": None,
                },
                {
                    "status": "ready",
                    "is_new_request": False,
                    "intent": None,
                    "tool_name": None,
                    "metrics": [],
                    "period": {"start_date": "2026-06-01", "end_date": "2026-12-31"},
                    "parameters": {"from": "2026-06-01", "to": "2026-12-31"},
                    "missing_fields": [],
                    "clarification_question": None,
                },
            ]
        )
        mock_generate = AsyncMock(side_effect=["May-Dec answer", "June-Dec answer"])
        self._use_stub_provider("gemini", mock_understand, mock_generate)

        t1 = await self.workflow.run(
            AskRequest(
                question="Calculate total revenue, total expenses, and net profit from May 2026 to December 2026.",
                conversation_id="conv-test-8",
            )
        )
        self.assertEqual(t1["period"]["start_date"], "2026-05-01")

        t2 = await self.workflow.run(
            AskRequest(
                question="Change the period to June 2026 to December 2026.",
                conversation_id="conv-test-8",
            )
        )

        self.assertEqual(t2["status"], "ok")
        self.assertEqual(t2["metrics"], ["total_revenue", "total_expenses", "net_profit"])
        self.assertEqual(t2["period"]["start_date"], "2026-06-01")
        self.assertEqual(t2["period"]["end_date"], "2026-12-31")
        self.mock_api.assert_any_await(
            "get_income_statement",
            {"from": "2026-06-01", "to": "2026-12-31"},
            access_token=None,
            response_language="en",
        )

    def test_9_deterministic_normalization_rules(self):
        self.assertEqual(normalize_metrics([], fallback_text="What were sales?"), ["total_revenue"])
        self.assertEqual(normalize_metrics([], fallback_text="How many units sold?"), ["units_sold"])
        self.assertEqual(
            normalize_metrics([], fallback_text="Calculate total revenue, total expenses, and net profit"),
            ["total_revenue", "total_expenses", "net_profit"],
        )
        p_range = parse_period_from_text("From May 2026 to December 2026")
        self.assertEqual((p_range.start_date, p_range.end_date), ("2026-05-01", "2026-12-31"))
        p_shared = parse_period_from_text("From May to December 2026")
        self.assertEqual((p_shared.start_date, p_shared.end_date), ("2026-05-01", "2026-12-31"))
        p_last_month = parse_period_from_text("Show sales for last month", reference_date=date(2026, 12, 7))
        self.assertEqual((p_last_month.start_date, p_last_month.end_date), ("2026-11-01", "2026-11-30"))

        malformed_with_trailing_comma = (
            '```json\n{\n "status": "ready",\n "intent": "financial_analysis",\n '
            '"tool_name": "get_income_statement",\n "metrics": ["total_revenue",],\n '
            '"period": {"start_date": "2026-05-01", "end_date": "2026-12-31",},\n}\n```'
        )
        parsed = parse_model_json(malformed_with_trailing_comma)
        self.assertEqual(parsed["status"], "ready")
        self.assertEqual(parsed["metrics"], ["total_revenue"])

    def test_10_fastapi_ask_endpoint_multi_turn_integration(self):
        mock_understand = AsyncMock(
            side_effect=[
                {
                    "status": "clarification",
                    "intent": "financial_analysis",
                    "tool_name": "get_income_statement",
                    "metrics": ["total_revenue", "total_expenses", "net_profit"],
                    "period": None,
                    "missing_fields": ["period"],
                    "clarification_question": "What period would you like?",
                },
                {
                    "status": "ready",
                    "intent": "financial_analysis",
                    "tool_name": "get_income_statement",
                    "metrics": ["total_revenue", "total_expenses", "net_profit"],
                    "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                    "parameters": {"from": "2026-05-01", "to": "2026-12-31"},
                    "missing_fields": [],
                    "clarification_question": None,
                },
            ]
        )
        mock_generate = AsyncMock(return_value="Revenue 250k, Expenses 90k, Net Profit 110k.")
        self._use_stub_provider("gemini", mock_understand, mock_generate)
        test_app = create_app(cfg=self.settings, container=self.container)

        with TestClient(test_app) as client:
            r1 = client.post("/ask", json={"question": "Calculate revenue, expenses, and net profit"})
            self.assertEqual(r1.status_code, 200)
            b1 = r1.json()
            self.assertEqual(b1["status"], "needs_clarification")
            conv_id = b1["conversation_id"]
            self.assertTrue(conv_id)

            r2 = client.post(
                "/ask",
                json={
                    "question": "From May 1, 2026 to December 31, 2026",
                    "conversation_id": conv_id,
                },
            )
            self.assertEqual(r2.status_code, 200)
            b2 = r2.json()
            self.assertEqual(b2["status"], "ok")
            self.assertEqual(b2["conversation_id"], conv_id)
            self.assertEqual(b2["metrics"], ["total_revenue", "total_expenses", "net_profit"])
            self.assertEqual(b2["period"]["start_date"], "2026-05-01")

    def test_11_frontend_static_assets_served(self):
        test_app = create_app(cfg=self.settings, container=self.container)
        with TestClient(test_app) as client:
            r_index = client.get("/")
            self.assertEqual(r_index.status_code, 200)
            self.assertIn("AI Assistant", r_index.text)

            r_css = client.get("/static/styles.css")
            self.assertEqual(r_css.status_code, 200)
            self.assertIn(".app-shell", r_css.text)

            r_js = client.get("/static/app.js")
            self.assertEqual(r_js.status_code, 200)
            self.assertIn("/ask", r_js.text)

    def test_12_arabic_clarification_fallback_and_guard(self):
        from app.ai.schemas import ConversationState
        from app.ai.workflows.conversation_manager import merge_extraction_into_state
        from app.services.tool_registry import DEFAULT_TOOLS

        # Missing period on Arabic request -> Arabic fallback clarification with Arabic metric names
        s1 = merge_extraction_into_state(
            ConversationState(conversation_id="ar-conv-1"),
            "احسب إجمالي الإيرادات وصافي الربح",
            {
                "status": "clarification",
                "intent": "financial_analysis",
                "tool_name": "get_income_statement",
                "metrics": ["total_revenue", "net_profit"],
                "period": None,
                "missing_fields": ["period"],
                "clarification_question": None,
            },
            DEFAULT_TOOLS,
        )
        self.assertEqual(s1.status, "needs_clarification")
        self.assertIn("ما الفترة الزمنية", s1.pending_clarification)
        self.assertIn("إجمالي الإيرادات", s1.pending_clarification)
        self.assertIn("صافي الربح", s1.pending_clarification)

        # Spurious Arabic clarification when period & metrics are already present -> proceeds as ready
        s2 = merge_extraction_into_state(
            s1,
            "من 2026-05-01 إلى 2026-12-31",
            {
                "status": "clarification",
                "intent": None,
                "tool_name": None,
                "metrics": [],
                "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                "missing_fields": [],
                "clarification_question": "ما هي الفترة الزمنية المطلوبة؟",
            },
            DEFAULT_TOOLS,
        )
        self.assertEqual(s2.status, "ready")
        self.assertIsNone(s2.pending_clarification)


if __name__ == "__main__":
    unittest.main(verbosity=2)
