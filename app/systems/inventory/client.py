from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.systems.base.client import BaseSystemClient
from app.systems.inventory.endpoints import InventoryEndpoints


class InventoryClient(BaseSystemClient):
    """Dedicated HTTP client for the Inventory API endpoints."""

    async def get_overview(
        self,
        warehouse_id: int | None = None,
        category_id: int | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.OVERVIEW,
            {"warehouseId": warehouse_id, "categoryId": category_id},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_products(
        self,
        category_id: int | None = None,
        warehouse_id: int | None = None,
        search: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.PRODUCTS,
            {
                "categoryId": category_id,
                "warehouseId": warehouse_id,
                "search": search,
                "isActive": is_active,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_product_by_id(
        self,
        product_id: int,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.PRODUCT_BY_ID.format(product_id=product_id),
            access_token=access_token,
            response_language=response_language,
        )

    async def get_categories(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> list[dict[str, Any]]:
        return await self._get(
            InventoryEndpoints.CATEGORIES,
            access_token=access_token,
            response_language=response_language,
        )

    async def get_warehouses(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> list[dict[str, Any]]:
        return await self._get(
            InventoryEndpoints.WAREHOUSES,
            access_token=access_token,
            response_language=response_language,
        )

    async def get_stock_levels(
        self,
        product_id: int | None = None,
        category_id: int | None = None,
        warehouse_id: int | None = None,
        low_stock_only: bool | None = None,
        page: int = 1,
        page_size: int = 30,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.STOCK_LEVELS,
            {
                "productId": product_id,
                "categoryId": category_id,
                "warehouseId": warehouse_id,
                "lowStockOnly": low_stock_only,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_stock_movements(
        self,
        product_id: int | None = None,
        warehouse_id: int | None = None,
        movement_type: str | None = None,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        page: int = 1,
        page_size: int = 30,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.STOCK_MOVEMENTS,
            {
                "productId": product_id,
                "warehouseId": warehouse_id,
                "movementType": movement_type,
                "from": from_date,
                "to": to_date,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_low_stock(
        self,
        warehouse_id: int | None = None,
        category_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.LOW_STOCK,
            {
                "warehouseId": warehouse_id,
                "categoryId": category_id,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_valuation(
        self,
        warehouse_id: int | None = None,
        category_id: int | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.VALUATION,
            {"warehouseId": warehouse_id, "categoryId": category_id},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_top_selling_products(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        category_id: int | None = None,
        limit: int = 10,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.TOP_SELLING_PRODUCTS,
            {
                "from": from_date,
                "to": to_date,
                "categoryId": category_id,
                "limit": limit,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_slow_moving_products(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        category_id: int | None = None,
        limit: int = 10,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            InventoryEndpoints.SLOW_MOVING_PRODUCTS,
            {
                "from": from_date,
                "to": to_date,
                "categoryId": category_id,
                "limit": limit,
            },
            access_token=access_token,
            response_language=response_language,
        )
