from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.services.pagination import validate_dict
from app.systems.ai_context.client import AIContextClient
from app.systems.ai_context.schemas import (
    AccountingContextResponse,
    DataSummaryResponse,
    HealthResponse,
    InventoryContextResponse,
    OrdersContextResponse,
)

class SystemOverviewService:
    """Business service for external API health, data summary, and AI context payloads."""

    def __init__(self, client: AIContextClient) -> None:
        self._client = client

    async def get_health(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_health(
            access_token=access_token, response_language=response_language
        )
        return validate_dict(HealthResponse, data)

    async def get_data_summary(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_data_summary(
            access_token=access_token, response_language=response_language
        )
        return validate_dict(DataSummaryResponse, data)

    async def get_accounting_context(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_accounting_context(
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(AccountingContextResponse, data)

    async def get_inventory_context(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        category_id: int | None = None,
        warehouse_id: int | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_inventory_context(
            from_date=from_date,
            to_date=to_date,
            category_id=category_id,
            warehouse_id=warehouse_id,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(InventoryContextResponse, data)

    async def get_orders_context(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        customer_id: int | None = None,
        supplier_id: int | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_orders_context(
            from_date=from_date,
            to_date=to_date,
            customer_id=customer_id,
            supplier_id=supplier_id,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(OrdersContextResponse, data)
