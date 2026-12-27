from __future__ import annotations

import asyncio
from datetime import date, datetime
from typing import Any

from app.services.pagination import validate_dict, validate_list
from app.systems.base.schemas import PaginatedResponse
from app.systems.inventory.client import InventoryClient
from app.systems.inventory.schemas import (
    CategoryItem,
    InventoryOverviewResponse,
    InventoryValuationResponse,
    ProductDetailResponse,
    WarehouseItem,
)

class InventoryService:
    """Business domain service for products, stock levels, warehouses, and valuation."""

    def __init__(self, client: InventoryClient) -> None:
        self._client = client

    async def get_overview(
        self,
        warehouse_id: int | None = None,
        category_id: int | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_overview(
            warehouse_id=warehouse_id,
            category_id=category_id,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(InventoryOverviewResponse, data)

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
        data = await self._client.get_products(
            category_id=category_id,
            warehouse_id=warehouse_id,
            search=search,
            is_active=is_active,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_product_by_id(
        self,
        product_id: int,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_product_by_id(
            product_id=product_id, access_token=access_token, response_language=response_language
        )
        return validate_dict(ProductDetailResponse, data)

    async def get_categories(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> list[dict[str, Any]]:
        data = await self._client.get_categories(
            access_token=access_token, response_language=response_language
        )
        return validate_list(CategoryItem, data)

    async def get_warehouses(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> list[dict[str, Any]]:
        data = await self._client.get_warehouses(
            access_token=access_token, response_language=response_language
        )
        return validate_list(WarehouseItem, data)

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
        data = await self._client.get_stock_levels(
            product_id=product_id,
            category_id=category_id,
            warehouse_id=warehouse_id,
            low_stock_only=low_stock_only,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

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
        data = await self._client.get_stock_movements(
            product_id=product_id,
            warehouse_id=warehouse_id,
            movement_type=movement_type,
            from_date=from_date,
            to_date=to_date,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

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
        data = await self._client.get_low_stock(
            warehouse_id=warehouse_id,
            category_id=category_id,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_valuation(
        self,
        warehouse_id: int | None = None,
        category_id: int | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_valuation(
            warehouse_id=warehouse_id,
            category_id=category_id,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(InventoryValuationResponse, data)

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
        return await self._client.get_top_selling_products(
            from_date=from_date,
            to_date=to_date,
            category_id=category_id,
            limit=limit,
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
        return await self._client.get_slow_moving_products(
            from_date=from_date,
            to_date=to_date,
            category_id=category_id,
            limit=limit,
            access_token=access_token,
            response_language=response_language,
        )

    async def get_bundle(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        warehouse_id: int | None = None,
        category_id: int | None = None,
        product_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        """Concurrently fetch the core inventory datasets in one pass."""
        (
            overview,
            categories,
            warehouses,
            products,
            stock_levels,
            stock_movements,
            low_stock,
            valuation,
            top_selling,
            slow_moving,
        ) = await asyncio.gather(
            self.get_overview(
                warehouse_id=warehouse_id,
                category_id=category_id,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_categories(access_token=access_token, response_language=response_language),
            self.get_warehouses(access_token=access_token, response_language=response_language),
            self.get_products(
                category_id=category_id,
                warehouse_id=warehouse_id,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_stock_levels(
                product_id=product_id,
                category_id=category_id,
                warehouse_id=warehouse_id,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_stock_movements(
                product_id=product_id,
                warehouse_id=warehouse_id,
                from_date=from_date,
                to_date=to_date,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_low_stock(
                warehouse_id=warehouse_id,
                category_id=category_id,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_valuation(
                warehouse_id=warehouse_id,
                category_id=category_id,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_top_selling_products(
                from_date=from_date,
                to_date=to_date,
                category_id=category_id,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_slow_moving_products(
                from_date=from_date,
                to_date=to_date,
                category_id=category_id,
                access_token=access_token,
                response_language=response_language,
            ),
        )
        return {
            "overview": overview,
            "categories": categories,
            "warehouses": warehouses,
            "products": products,
            "stockLevels": stock_levels,
            "stockMovements": stock_movements,
            "lowStock": low_stock,
            "valuation": valuation,
            "topSellingProducts": top_selling,
            "slowMovingProducts": slow_moving,
        }
