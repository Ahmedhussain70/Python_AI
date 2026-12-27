from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Query

from app.core.app_container import get_inventory_service
from app.services.inventory_service import InventoryService

router = APIRouter(tags=["Inventory"])


@router.get("")
async def get_inventory_bundle(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    warehouse_id: int | None = Query(default=None, alias="warehouseId"),
    category_id: int | None = Query(default=None, alias="categoryId"),
    product_id: int | None = Query(default=None, alias="productId"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: InventoryService = Depends(get_inventory_service),
):
    """Fetch combined inventory valuation, stock, and movement summaries from .NET."""
    return await service.get_bundle(
        from_date=from_date,
        to_date=to_date,
        warehouse_id=warehouse_id,
        category_id=category_id,
        product_id=product_id,
        page=page,
        page_size=page_size,
    )


@router.get("/overview")
async def get_inventory_overview(
    warehouse_id: int | None = Query(default=None, alias="warehouseId"),
    category_id: int | None = Query(default=None, alias="categoryId"),
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_overview(
        warehouse_id=warehouse_id,
        category_id=category_id,
    )


@router.get("/products")
async def get_products(
    category_id: int | None = Query(default=None, alias="categoryId"),
    warehouse_id: int | None = Query(default=None, alias="warehouseId"),
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None, alias="isActive"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_products(
        category_id=category_id,
        warehouse_id=warehouse_id,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size,
    )


@router.get("/products/{product_id}")
async def get_product_by_id(
    product_id: int,
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_product_by_id(product_id=product_id)


@router.get("/categories")
async def get_categories(
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_categories()


@router.get("/warehouses")
async def get_warehouses(
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_warehouses()


@router.get("/stock-levels")
async def get_stock_levels(
    product_id: int | None = Query(default=None, alias="productId"),
    category_id: int | None = Query(default=None, alias="categoryId"),
    warehouse_id: int | None = Query(default=None, alias="warehouseId"),
    low_stock_only: bool | None = Query(default=None, alias="lowStockOnly"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, alias="pageSize", ge=1, le=100),
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_stock_levels(
        product_id=product_id,
        category_id=category_id,
        warehouse_id=warehouse_id,
        low_stock_only=low_stock_only,
        page=page,
        page_size=page_size,
    )


@router.get("/stock-movements")
async def get_stock_movements(
    product_id: int | None = Query(default=None, alias="productId"),
    warehouse_id: int | None = Query(default=None, alias="warehouseId"),
    movement_type: str | None = Query(default=None, alias="movementType"),
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, alias="pageSize", ge=1, le=100),
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_stock_movements(
        product_id=product_id,
        warehouse_id=warehouse_id,
        movement_type=movement_type,
        from_date=from_date,
        to_date=to_date,
        page=page,
        page_size=page_size,
    )


@router.get("/low-stock")
async def get_low_stock(
    warehouse_id: int | None = Query(default=None, alias="warehouseId"),
    category_id: int | None = Query(default=None, alias="categoryId"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_low_stock(
        warehouse_id=warehouse_id,
        category_id=category_id,
        page=page,
        page_size=page_size,
    )


@router.get("/valuation")
async def get_inventory_valuation(
    warehouse_id: int | None = Query(default=None, alias="warehouseId"),
    category_id: int | None = Query(default=None, alias="categoryId"),
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_valuation(
        warehouse_id=warehouse_id,
        category_id=category_id,
    )


@router.get("/top-selling-products")
async def get_top_selling_products(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    category_id: int | None = Query(default=None, alias="categoryId"),
    limit: int = Query(default=10, ge=1, le=50),
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_top_selling_products(
        from_date=from_date,
        to_date=to_date,
        category_id=category_id,
        limit=limit,
    )


@router.get("/slow-moving-products")
async def get_slow_moving_products(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    category_id: int | None = Query(default=None, alias="categoryId"),
    limit: int = Query(default=10, ge=1, le=50),
    service: InventoryService = Depends(get_inventory_service),
):
    return await service.get_slow_moving_products(
        from_date=from_date,
        to_date=to_date,
        category_id=category_id,
        limit=limit,
    )
