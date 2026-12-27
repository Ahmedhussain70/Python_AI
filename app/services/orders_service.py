from __future__ import annotations

import asyncio
from datetime import date, datetime
from typing import Any

from app.services.pagination import validate_dict
from app.systems.base.schemas import PaginatedResponse
from app.systems.orders.client import OrdersClient
from app.systems.orders.schemas import (
    MonthlySalesResponse,
    OrderDetailResponse,
    OrdersOverviewResponse,
    OrderStatusSummaryResponse,
)


class OrdersService:
    """Business domain service for sales orders, purchase orders, returns, and unpaid orders."""

    def __init__(self, client: OrdersClient) -> None:
        self._client = client

    async def get_orders(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        status: str | None = None,
        payment_status: str | None = None,
        customer_id: int | None = None,
        supplier_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_orders(
            from_date=from_date,
            to_date=to_date,
            status=status,
            payment_status=payment_status,
            customer_id=customer_id,
            supplier_id=supplier_id,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_order_by_id(
        self,
        order_id: int,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_order_by_id(
            order_id=order_id, access_token=access_token, response_language=response_language
        )
        return validate_dict(OrderDetailResponse, data)

    async def get_overview(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_overview(
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(OrdersOverviewResponse, data)

    async def get_sales_orders(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        status: str | None = None,
        payment_status: str | None = None,
        customer_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_sales_orders(
            from_date=from_date,
            to_date=to_date,
            status=status,
            payment_status=payment_status,
            customer_id=customer_id,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_purchase_orders(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        status: str | None = None,
        payment_status: str | None = None,
        supplier_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_purchase_orders(
            from_date=from_date,
            to_date=to_date,
            status=status,
            payment_status=payment_status,
            supplier_id=supplier_id,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_top_customers(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        limit: int = 10,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._client.get_top_customers(
            from_date=from_date,
            to_date=to_date,
            limit=limit,
            access_token=access_token,
            response_language=response_language,
        )

    async def get_order_status_summary(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_order_status_summary(
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(OrderStatusSummaryResponse, data)

    async def get_monthly_sales(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        customer_id: int | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_monthly_sales(
            from_date=from_date,
            to_date=to_date,
            customer_id=customer_id,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(MonthlySalesResponse, data)

    async def get_sales_returns(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        customer_id: int | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_sales_returns(
            from_date=from_date,
            to_date=to_date,
            customer_id=customer_id,
            status=status,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_unpaid_orders(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        customer_id: int | None = None,
        supplier_id: int | None = None,
        order_type: str | None = "Sales",
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_unpaid_orders(
            from_date=from_date,
            to_date=to_date,
            customer_id=customer_id,
            supplier_id=supplier_id,
            order_type=order_type,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_bundle(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        status: str | None = None,
        customer_id: int | None = None,
        supplier_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        """Concurrently fetch the core orders datasets in one pass."""
        (
            overview,
            orders,
            sales,
            purchases,
            top_customers,
            status_summary,
            monthly_sales,
            returns,
            unpaid_orders,
        ) = await asyncio.gather(
            self.get_overview(
                from_date=from_date,
                to_date=to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_orders(
                from_date=from_date,
                to_date=to_date,
                status=status,
                customer_id=customer_id,
                supplier_id=supplier_id,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_sales_orders(
                from_date=from_date,
                to_date=to_date,
                status=status,
                customer_id=customer_id,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_purchase_orders(
                from_date=from_date,
                to_date=to_date,
                status=status,
                supplier_id=supplier_id,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_top_customers(
                from_date=from_date,
                to_date=to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_order_status_summary(
                from_date=from_date,
                to_date=to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_monthly_sales(
                from_date=from_date,
                to_date=to_date,
                customer_id=customer_id,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_sales_returns(
                from_date=from_date,
                to_date=to_date,
                customer_id=customer_id,
                status=status,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_unpaid_orders(
                from_date=from_date,
                to_date=to_date,
                customer_id=customer_id,
                supplier_id=supplier_id,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
        )
        return {
            "overview": overview,
            "orders": orders,
            "sales": sales,
            "purchases": purchases,
            "topCustomers": top_customers,
            "orderStatusSummary": status_summary,
            "monthlySales": monthly_sales,
            "returns": returns,
            "unpaidOrders": unpaid_orders,
        }
