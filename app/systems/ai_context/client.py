from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.systems.ai_context.endpoints import AIContextEndpoints
from app.systems.base.client import BaseSystemClient


class AIContextClient(BaseSystemClient):
    """Dedicated HTTP client for the .NET AIController endpoints."""

    async def get_health(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AIContextEndpoints.HEALTH,
            access_token=access_token,
            response_language=response_language,
        )

    async def get_data_summary(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AIContextEndpoints.DATA_SUMMARY,
            access_token=access_token,
            response_language=response_language,
        )

    async def get_accounting_context(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AIContextEndpoints.ACCOUNTING_CONTEXT,
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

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
        return await self._get(
            AIContextEndpoints.INVENTORY_CONTEXT,
            {
                "from": from_date,
                "to": to_date,
                "categoryId": category_id,
                "warehouseId": warehouse_id,
            },
            access_token=access_token,
            response_language=response_language,
        )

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
        return await self._get(
            AIContextEndpoints.ORDERS_CONTEXT,
            {
                "from": from_date,
                "to": to_date,
                "customerId": customer_id,
                "supplierId": supplier_id,
            },
            access_token=access_token,
            response_language=response_language,
        )
