from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.systems.base.client import BaseSystemClient
from app.systems.orders.endpoints import OrdersEndpoints


class OrdersClient(BaseSystemClient):
    """Dedicated HTTP client for the Orders API endpoints."""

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
        return await self._get(
            OrdersEndpoints.ORDERS,
            {
                "from": from_date,
                "to": to_date,
                "status": status,
                "paymentStatus": payment_status,
                "customerId": customer_id,
                "supplierId": supplier_id,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_order_by_id(
        self,
        order_id: int,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            OrdersEndpoints.ORDER_BY_ID.format(order_id=order_id),
            access_token=access_token,
            response_language=response_language,
        )

    async def get_overview(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            OrdersEndpoints.OVERVIEW,
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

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
        return await self._get(
            OrdersEndpoints.SALES,
            {
                "from": from_date,
                "to": to_date,
                "status": status,
                "paymentStatus": payment_status,
                "customerId": customer_id,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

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
        return await self._get(
            OrdersEndpoints.PURCHASES,
            {
                "from": from_date,
                "to": to_date,
                "status": status,
                "paymentStatus": payment_status,
                "supplierId": supplier_id,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_top_customers(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        limit: int = 10,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            OrdersEndpoints.TOP_CUSTOMERS,
            {"from": from_date, "to": to_date, "limit": limit},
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
        return await self._get(
            OrdersEndpoints.ORDER_STATUS_SUMMARY,
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_monthly_sales(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        customer_id: int | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            OrdersEndpoints.MONTHLY_SALES,
            {"from": from_date, "to": to_date, "customerId": customer_id},
            access_token=access_token,
            response_language=response_language,
        )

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
        return await self._get(
            OrdersEndpoints.RETURNS,
            {
                "from": from_date,
                "to": to_date,
                "customerId": customer_id,
                "status": status,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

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
        return await self._get(
            OrdersEndpoints.UNPAID_ORDERS,
            {
                "from": from_date,
                "to": to_date,
                "customerId": customer_id,
                "supplierId": supplier_id,
                "orderType": order_type,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )
