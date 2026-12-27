from __future__ import annotations


class AIContextEndpoints:
    """Centralized endpoint paths for the .NET AI context/health endpoints."""

    BASE = "/api/ai"
    HEALTH = f"{BASE}/health"
    DATA_SUMMARY = f"{BASE}/data-summary"
    ACCOUNTING_CONTEXT = f"{BASE}/accounting-context"
    INVENTORY_CONTEXT = f"{BASE}/inventory-context"
    ORDERS_CONTEXT = f"{BASE}/orders-context"
