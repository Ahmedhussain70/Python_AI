from __future__ import annotations

from typing import Any, Awaitable, Callable

from app.core.config import Settings
from app.infrastructure.http.client import SharedHTTPClient
from app.services.accounting_service import AccountingService
from app.services.system_overview_service import SystemOverviewService
from app.systems.accounting.endpoints import AccountingEndpoints
from app.systems.ai_context.endpoints import AIContextEndpoints

DEFAULT_TOOLS: dict[str, dict[str, Any]] = {
    "get_income_statement": {
        "method": "GET",
        "path": AccountingEndpoints.INCOME_STATEMENT,
        "description": "Get income statement (revenue, COGS, gross profit, operating expenses, net profit) for a date range.",
        "parameters": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
    },
    "get_accounting_overview": {
        "method": "GET",
        "path": AccountingEndpoints.OVERVIEW,
        "description": "Get accounting overview including profit and loss, cash/AR/AP balances, and cash flow for a date range.",
        "parameters": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
    },
    "get_accounting_context": {
        "method": "GET",
        "path": AIContextEndpoints.ACCOUNTING_CONTEXT,
        "description": "Get comprehensive accounting context: income statement, financial position, payments, receivables, payables, and monthly trend.",
        "parameters": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
    },
    "get_balance_sheet": {
        "method": "GET",
        "path": AccountingEndpoints.BALANCE_SHEET,
        "description": "Get balance sheet (assets, liabilities, equity) as of a specific date.",
        "parameters": {"asOf": "YYYY-MM-DD"},
    },
    "get_trial_balance": {
        "method": "GET",
        "path": AccountingEndpoints.TRIAL_BALANCE,
        "description": "Get trial balance across accounts for a date range.",
        "parameters": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
    },
    "get_sales_summary": {
        "method": "GET",
        "path": AccountingEndpoints.SALES_SUMMARY,
        "description": "Get sales summary (orders count, discounts, VAT, gross/net sales, collected, receivable, returns).",
        "parameters": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
    },
    "get_monthly_financial_summary": {
        "method": "GET",
        "path": AccountingEndpoints.MONTHLY_FINANCIAL_SUMMARY,
        "description": "Get month-by-month revenue, expenses, and net profit summary for a date range.",
        "parameters": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
    },
    "get_receivables": {
        "method": "GET",
        "path": AccountingEndpoints.RECEIVABLES,
        "description": "Get customer accounts receivable balances.",
        "parameters": {"onlyWithBalance": "bool", "search": "optional string"},
    },
    "get_payables": {
        "method": "GET",
        "path": AccountingEndpoints.PAYABLES,
        "description": "Get supplier accounts payable balances.",
        "parameters": {"onlyWithBalance": "bool", "search": "optional string"},
    },
    "get_inventory_context": {
        "method": "GET",
        "path": AIContextEndpoints.INVENTORY_CONTEXT,
        "description": "Get inventory valuation, low-stock alerts, top-selling and slow-moving products.",
        "parameters": {
            "from": "YYYY-MM-DD",
            "to": "YYYY-MM-DD",
            "categoryId": "optional int",
            "warehouseId": "optional int",
        },
    },
    "get_orders_context": {
        "method": "GET",
        "path": AIContextEndpoints.ORDERS_CONTEXT,
        "description": "Get sales and purchase orders context, order counts, returns, and unpaid orders.",
        "parameters": {
            "from": "YYYY-MM-DD",
            "to": "YYYY-MM-DD",
            "customerId": "optional int",
            "supplierId": "optional int",
        },
    },
}


def normalize_tool_params(parameters: dict[str, Any] | None, tool: dict[str, Any]) -> dict[str, Any]:
    """Strip empty params and map generic start_date/end_date aliases to tool keys."""
    cleaned = {k: v for k, v in (parameters or {}).items() if v is not None and v != ""}
    tool_params = tool.get("parameters") or {}
    if "start_date" in cleaned and "from" in tool_params and "from" not in cleaned:
        cleaned["from"] = cleaned.pop("start_date")
    if "end_date" in cleaned:
        if "asOf" in tool_params and "asOf" not in cleaned:
            cleaned["asOf"] = cleaned.pop("end_date")
        elif "to" in tool_params and "to" not in cleaned:
            cleaned["to"] = cleaned.pop("end_date")
    return cleaned


def _parse_bool(value: Any, default: bool = True) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lower = value.strip().lower()
        if lower in {"true", "1", "yes"}:
            return True
        if lower in {"false", "0", "no"}:
            return False
    return default


def _parse_optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


ToolHandler = Callable[[dict[str, Any], str | None, str], Awaitable[Any]]


class ToolRegistry:
    """Resolves AI tool calls through domain services (never ad-hoc HTTP clients)."""

    def __init__(
        self,
        *,
        settings: Settings,
        accounting_service: AccountingService,
        system_overview_service: SystemOverviewService,
        http_client: SharedHTTPClient,
    ) -> None:
        self._settings = settings
        self._accounting = accounting_service
        self._overview = system_overview_service
        self._http = http_client
        self._handlers: dict[str, ToolHandler] = {
            "get_income_statement": lambda p, t, lang: self._accounting.get_income_statement(
                from_date=p.get("from"), to_date=p.get("to"), access_token=t, response_language=lang
            ),
            "get_accounting_overview": lambda p, t, lang: self._accounting.get_overview(
                from_date=p.get("from"), to_date=p.get("to"), access_token=t, response_language=lang
            ),
            "get_balance_sheet": lambda p, t, lang: self._accounting.get_balance_sheet(
                as_of=p.get("asOf"), access_token=t, response_language=lang
            ),
            "get_trial_balance": lambda p, t, lang: self._accounting.get_trial_balance(
                from_date=p.get("from"), to_date=p.get("to"), access_token=t, response_language=lang
            ),
            "get_sales_summary": lambda p, t, lang: self._accounting.get_sales_summary(
                from_date=p.get("from"), to_date=p.get("to"), access_token=t, response_language=lang
            ),
            "get_monthly_financial_summary": lambda p, t, lang: self._accounting.get_monthly_financial_summary(
                from_date=p.get("from"), to_date=p.get("to"), access_token=t, response_language=lang
            ),
            "get_receivables": lambda p, t, lang: self._accounting.get_receivables(
                only_with_balance=_parse_bool(p.get("onlyWithBalance"), True),
                search=p.get("search"),
                access_token=t,
                response_language=lang,
            ),
            "get_payables": lambda p, t, lang: self._accounting.get_payables(
                only_with_balance=_parse_bool(p.get("onlyWithBalance"), True),
                search=p.get("search"),
                access_token=t,
                response_language=lang,
            ),
            "get_accounting_context": lambda p, t, lang: self._overview.get_accounting_context(
                from_date=p.get("from"), to_date=p.get("to"), access_token=t, response_language=lang
            ),
            "get_inventory_context": lambda p, t, lang: self._overview.get_inventory_context(
                from_date=p.get("from"),
                to_date=p.get("to"),
                category_id=_parse_optional_int(p.get("categoryId")),
                warehouse_id=_parse_optional_int(p.get("warehouseId")),
                access_token=t,
                response_language=lang,
            ),
            "get_orders_context": lambda p, t, lang: self._overview.get_orders_context(
                from_date=p.get("from"),
                to_date=p.get("to"),
                customer_id=_parse_optional_int(p.get("customerId")),
                supplier_id=_parse_optional_int(p.get("supplierId")),
                access_token=t,
                response_language=lang,
            ),
        }

    def get_tools(self) -> dict[str, dict[str, Any]]:
        """Return configured tools override if set, otherwise built-in defaults."""
        configured = self._settings.get_tools_override()
        return configured if configured else DEFAULT_TOOLS

    def get_prompt_catalog(self) -> dict[str, dict[str, Any]]:
        """Return model-safe tool descriptions and parameter specs."""
        return {
            name: {
                "description": cfg.get("description", name),
                "parameters": cfg.get("parameters", {}),
            }
            for name, cfg in self.get_tools().items()
        }

    async def execute(
        self,
        tool_name: str,
        parameters: dict[str, Any] | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> Any:
        tools = self.get_tools()
        tool = tools.get(tool_name)
        if not tool:
            raise ValueError("Requested accounting operation is not configured")

        cleaned_params = normalize_tool_params(parameters or {}, tool)
        override = self._settings.get_tools_override()

        # Route built-in tools directly through the appropriate domain service.
        if not override and tool_name in self._handlers:
            return await self._handlers[tool_name](cleaned_params, access_token, response_language)

        # Custom tools configured via ACCOUNTING_TOOLS_JSON still reuse SharedHTTPClient.
        method = str(tool.get("method", "GET")).upper()
        path = str(tool["path"])
        return await self._http.request(
            method,
            path,
            params=cleaned_params if method == "GET" else None,
            json_body=cleaned_params if method != "GET" else None,
            access_token=access_token,
            response_language=response_language,
        )
