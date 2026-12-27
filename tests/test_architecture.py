from __future__ import annotations

import logging
import unittest
from unittest.mock import AsyncMock

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.app_container import build_container
from app.core.logging import SecretRedactionFilter, redact_sensitive_text
from app.infrastructure.http.client import (
    SharedHTTPClient,
    clean_query_params,
    normalize_base_url,
    resolve_verify_ssl,
)
from app.infrastructure.http.exceptions import (
    HTTPConnectionError,
    HTTPErrorResponse,
    HTTPInvalidResponseError,
)
from app.main import create_app
from app.services.accounting_service import AccountingService
from app.services.system_overview_service import SystemOverviewService
from app.services.tool_registry import ToolRegistry
from app.systems.accounting.client import AccountingClient
from app.systems.accounting.endpoints import AccountingEndpoints
from app.systems.ai_context.client import AIContextClient
from app.systems.ai_context.endpoints import AIContextEndpoints
from app.systems.inventory.client import InventoryClient
from app.systems.inventory.endpoints import InventoryEndpoints
from app.systems.orders.client import OrdersClient
from app.systems.orders.endpoints import OrdersEndpoints


class SharedHTTPClientAndSecurityTests(unittest.IsolatedAsyncioTestCase):
    def test_url_ssl_and_query_helpers(self):
        self.assertEqual(normalize_base_url("http://localhost:5085/api/"), "http://localhost:5085")
        self.assertEqual(normalize_base_url("https://api.example.com/"), "https://api.example.com")
        self.assertFalse(resolve_verify_ssl("https://localhost:7278", None))
        self.assertTrue(resolve_verify_ssl("https://api.example.com", None))
        self.assertTrue(resolve_verify_ssl("https://localhost:7278", True))
        self.assertEqual(
            clean_query_params({"from": "2026-01-01", "active": True, "empty": None}),
            {"from": "2026-01-01", "active": "true"},
        )

    def test_secret_redaction_filter(self):
        raw = "Authorization: Bearer super.secret.jwt api_key=sk-1234567890abcdef token"
        redacted = redact_sensitive_text(raw)
        self.assertNotIn("super.secret.jwt", redacted)
        self.assertNotIn("sk-1234567890abcdef", redacted)
        self.assertIn("[REDACTED]", redacted)

        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Calling with Bearer my-secret-token",
            args=(),
            exc_info=None,
        )
        SecretRedactionFilter().filter(record)
        self.assertNotIn("my-secret-token", record.getMessage())

    async def test_shared_http_client_forwards_token_and_retries_get(self):
        attempts = 0
        seen_auth: list[str | None] = []

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            seen_auth.append(request.headers.get("authorization"))
            if attempts == 1:
                return httpx.Response(503, json={"message": "temporary"})
            return httpx.Response(200, json={"ok": True})

        http_client = SharedHTTPClient(
            "http://testserver/api",
            max_retries=2,
            retry_backoff_seconds=0.0,
        )
        http_client._client = httpx.AsyncClient(
            base_url="http://testserver",
            transport=httpx.MockTransport(handler),
        )
        try:
            result = await http_client.get("/api/accounting/overview", access_token="jwt-abc")
            self.assertEqual(result, {"ok": True})
            self.assertEqual(attempts, 2)
            self.assertEqual(seen_auth, ["Bearer jwt-abc", "Bearer jwt-abc"])
        finally:
            await http_client.close()

    async def test_shared_http_client_raises_typed_errors(self):
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/not-found":
                return httpx.Response(404, json={"message": "missing"})
            if request.url.path == "/api/bad-json":
                return httpx.Response(200, text="<html>oops</html>")
            raise httpx.ConnectError("down")

        http_client = SharedHTTPClient(
            "http://testserver",
            max_retries=0,
            retry_backoff_seconds=0.0,
        )
        http_client._client = httpx.AsyncClient(
            base_url="http://testserver",
            transport=httpx.MockTransport(handler),
        )
        try:
            with self.assertRaises(HTTPErrorResponse) as err_404:
                await http_client.get("/api/not-found")
            self.assertEqual(err_404.exception.status_code, 404)
            self.assertEqual(err_404.exception.message, "missing")

            with self.assertRaises(HTTPInvalidResponseError):
                await http_client.get("/api/bad-json")

            with self.assertRaises(HTTPConnectionError):
                await http_client.get("/api/down")

            with self.assertRaises(ValueError):
                await http_client.get("../secret")
        finally:
            await http_client.close()


class SystemsAndRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_system_clients_use_own_endpoints_and_injected_http(self):
        mock_http = AsyncMock()
        mock_http.get = AsyncMock(return_value={"ok": True})

        accounting = AccountingClient(mock_http)
        inventory = InventoryClient(mock_http)
        orders = OrdersClient(mock_http)
        ai_ctx = AIContextClient(mock_http)

        await accounting.get_income_statement("2026-01-01", "2026-01-31", access_token="t1")
        mock_http.get.assert_awaited_with(
            AccountingEndpoints.INCOME_STATEMENT,
            params={"from": "2026-01-01", "to": "2026-01-31"},
            access_token="t1",
            response_language="en",
        )

        await inventory.get_product_by_id(42)
        mock_http.get.assert_awaited_with(
            InventoryEndpoints.PRODUCT_BY_ID.format(product_id=42),
            params=None,
            access_token=None,
            response_language="en",
        )

        await orders.get_order_by_id(7)
        mock_http.get.assert_awaited_with(
            OrdersEndpoints.ORDER_BY_ID.format(order_id=7),
            params=None,
            access_token=None,
            response_language="en",
        )

        await ai_ctx.get_health()
        mock_http.get.assert_awaited_with(
            AIContextEndpoints.HEALTH,
            params=None,
            access_token=None,
            response_language="en",
        )

    async def test_tool_registry_routes_builtin_tools_through_services(self):
        cfg = Settings(_env_file=None, accounting_tools_json="{}")
        accounting_service = AsyncMock(spec=AccountingService)
        accounting_service.get_income_statement = AsyncMock(return_value={"netProfit": 500})
        overview_service = AsyncMock(spec=SystemOverviewService)
        mock_http = AsyncMock(spec=SharedHTTPClient)

        registry = ToolRegistry(
            settings=cfg,
            accounting_service=accounting_service,
            system_overview_service=overview_service,
            http_client=mock_http,
        )
        res = await registry.execute(
            "get_income_statement",
            {"start_date": "2026-01-01", "end_date": "2026-01-31"},
            access_token="tok-123",
        )
        self.assertEqual(res, {"netProfit": 500})
        accounting_service.get_income_statement.assert_awaited_once_with(
            from_date="2026-01-01",
            to_date="2026-01-31",
            access_token="tok-123",
            response_language="en",
        )
        mock_http.request.assert_not_awaited()

    def test_v1_and_legacy_routes_registered(self):
        cfg = Settings(_env_file=None, gemini_api_key="", anthropic_api_key="")
        container = build_container(cfg)
        container.system_overview_service = AsyncMock(spec=SystemOverviewService)
        container.system_overview_service.get_health = AsyncMock(return_value={"status": "Healthy"})
        container.accounting_service = AsyncMock(spec=AccountingService)
        container.accounting_service.get_income_statement = AsyncMock(return_value={"netProfit": 1})
        container.inventory_service.get_products = AsyncMock(return_value={"items": []})
        container.orders_service.get_order_by_id = AsyncMock(return_value={"id": 7})
        app = create_app(cfg=cfg, container=container)

        openapi_paths = set(app.openapi()["paths"].keys())
        expected_openapi_paths = {
            "/health",
            "/ask",
            "/knowledge/ingest",
            "/cache/invalidate",
            "/api/v1/health",
            "/api/v1/ask",
            "/api/v1/knowledge/ingest",
            "/api/v1/cache/invalidate",
            "/api/v1/accounting",
            "/api/v1/accounting/income-statement",
            "/api/v1/inventory",
            "/api/v1/inventory/products",
            "/api/v1/orders",
            "/api/v1/orders/{order_id}",
            "/api/v1/ai/health",
        }
        self.assertTrue(
            expected_openapi_paths.issubset(openapi_paths),
            f"Missing OpenAPI paths: {expected_openapi_paths - openapi_paths}",
        )

        with TestClient(app) as client:
            self.assertEqual(client.get("/health").status_code, 200)
            self.assertEqual(client.get("/api/v1/health").status_code, 200)
            self.assertEqual(client.get("/api/data/health").status_code, 200)
            self.assertEqual(client.get("/api/v1/ai/health").status_code, 200)
            self.assertEqual(client.get("/api/data/ai/health").status_code, 200)
            self.assertEqual(client.get("/api/v1/accounting/income-statement").status_code, 200)
            self.assertEqual(client.get("/api/data/accounting/income-statement").status_code, 200)
            self.assertEqual(client.get("/api/v1/inventory/products").status_code, 200)
            self.assertEqual(client.get("/api/data/inventory/products").status_code, 200)
            self.assertEqual(client.get("/api/v1/orders/7").status_code, 200)
            self.assertEqual(client.get("/api/data/orders/7").status_code, 200)
            # Unconfigured Gemini returns clean 503 with standardized error_code
            r_ask = client.post("/api/v1/ask", json={"question": "Total revenue last month"})
            self.assertEqual(r_ask.status_code, 503)
            self.assertEqual(r_ask.json().get("error_code"), "gemini_not_configured")


class LanguageAwareErrorHandlingTests(unittest.IsolatedAsyncioTestCase):
    def _make_failing_http_client(self, exc_factory, *, max_retries: int = 2) -> SharedHTTPClient:
        def handler(_request: httpx.Request) -> httpx.Response:
            raise exc_factory()

        client = SharedHTTPClient(
            "http://10.0.0.55:5085",
            max_retries=max_retries,
            retry_backoff_seconds=0.0,
        )
        client._client = httpx.AsyncClient(
            base_url="http://10.0.0.55:5085",
            transport=httpx.MockTransport(handler),
        )
        return client

    async def test_http_connection_errors_arabic_english_and_backward_compatibility(self):
        cases = [
            (lambda: httpx.ReadTimeout("timed out"), 504, "upstream_timeout", "انتهت مهلة الاتصال"),
            (lambda: httpx.ConnectError("connection refused"), 503, "upstream_unavailable", "غير متاحة حالياً"),
            (lambda: httpx.NetworkError("socket reset"), 502, "upstream_network_error", "خطأ في الشبكة"),
        ]
        for exc_factory, expected_status, expected_code, expected_ar_fragment in cases:
            client = self._make_failing_http_client(exc_factory, max_retries=0)
            try:
                # Default (no response_language passed) -> English for backward compatibility
                with self.assertRaises(HTTPConnectionError) as default_err:
                    await client.get("/api/accounting/income-statement")
                self.assertEqual(default_err.exception.status_code, expected_status)
                self.assertEqual(default_err.exception.error_code, expected_code)
                self.assertIn("external service", default_err.exception.message.lower())
                self.assertNotIn("10.0.0.55", default_err.exception.message)

                # Arabic response_language -> Arabic message, English technical logs
                with self.assertLogs("app.infrastructure.http.client", level="WARNING") as logs:
                    with self.assertRaises(HTTPConnectionError) as ar_err:
                        await client.get("/api/accounting/income-statement", response_language="ar")
                self.assertEqual(ar_err.exception.status_code, expected_status)
                self.assertEqual(ar_err.exception.error_code, expected_code)
                self.assertIn(expected_ar_fragment, ar_err.exception.message)
                self.assertNotIn("10.0.0.55", ar_err.exception.message)
                self.assertTrue(any("HTTP " in line for line in logs.output))
            finally:
                await client.close()

    async def test_retry_failure_returns_localized_error_after_retries(self):
        attempts = 0

        def handler(_request: httpx.Request) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            raise httpx.ConnectError("refused")

        client = SharedHTTPClient(
            "http://10.0.0.55:5085",
            max_retries=2,
            retry_backoff_seconds=0.0,
        )
        client._client = httpx.AsyncClient(
            base_url="http://10.0.0.55:5085",
            transport=httpx.MockTransport(handler),
        )
        try:
            with self.assertRaises(HTTPConnectionError) as err:
                await client.get("/api/accounting/overview", response_language="ar")
            self.assertEqual(attempts, 3)
            self.assertEqual(err.exception.status_code, 503)
            self.assertEqual(err.exception.error_code, "upstream_unavailable")
            self.assertIn("الخدمة الخارجية غير متاحة", err.exception.message)
        finally:
            await client.close()

    def test_end_to_end_ask_propagates_prompt_language_to_http_errors(self):
        from types import SimpleNamespace
        from app.ai.workflows.question_workflow import QuestionWorkflow

        cfg = Settings(_env_file=None, ai_provider="gemini", gemini_api_key="test-key")
        container = build_container(cfg)
        container.cache_service = SimpleNamespace(
            get_conversation_state=AsyncMock(return_value=None),
            save_conversation_state=AsyncMock(return_value=None),
            delete_conversation_state=AsyncMock(return_value=None),
            get_answer_cache=AsyncMock(return_value=None),
            set_answer_cache=AsyncMock(return_value=False),
            get_data_cache=AsyncMock(return_value=None),
            set_data_cache=AsyncMock(return_value=None),
        )
        container.http_client._client = httpx.AsyncClient(
            base_url="http://10.0.0.55:5085",
            transport=httpx.MockTransport(lambda _req: (_ for _ in ()).throw(httpx.ConnectError("down"))),
        )
        container.knowledge_service = SimpleNamespace(
            find_similar_questions=AsyncMock(return_value=[]),
            retrieve_knowledge=AsyncMock(return_value=[]),
            save_question_example=AsyncMock(return_value=None),
        )
        stub_provider = SimpleNamespace(
            name="gemini",
            understand_question=AsyncMock(
                return_value={
                    "status": "ready",
                    "intent": "financial_analysis",
                    "tool_name": "get_income_statement",
                    "metrics": ["total_revenue"],
                    "period": {"start_date": "2026-05-01", "end_date": "2026-12-31"},
                    "parameters": {"from": "2026-05-01", "to": "2026-12-31"},
                    "missing_fields": [],
                    "clarification_question": None,
                }
            ),
            generate_answer=AsyncMock(return_value="ok"),
        )
        container.ai_provider_factory.register_provider("gemini", stub_provider)
        container.question_workflow = QuestionWorkflow(
            settings=cfg,
            provider_factory=container.ai_provider_factory,
            knowledge_service=container.knowledge_service,
            cache_service=container.cache_service,
            tool_registry=container.tool_registry,
        )

        app = create_app(cfg=cfg, container=container)
        with TestClient(app) as client:
            r_ar = client.post(
                "/api/v1/ask",
                json={"question": "ما هو إجمالي الإيرادات من مايو 2026 إلى ديسمبر 2026؟"},
            )
            self.assertEqual(r_ar.status_code, 503)
            self.assertIn("الخدمة الخارجية غير متاحة", r_ar.json()["detail"])
            self.assertNotIn("10.0.0.55", r_ar.json()["detail"])

            r_en = client.post(
                "/api/v1/ask",
                json={"question": "What is the total revenue from May 2026 to December 2026?"},
            )
            self.assertEqual(r_en.status_code, 503)
            self.assertIn("external service is currently unavailable", r_en.json()["detail"].lower())
            self.assertNotIn("10.0.0.55", r_en.json()["detail"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
