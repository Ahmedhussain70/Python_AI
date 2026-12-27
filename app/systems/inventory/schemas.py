from __future__ import annotations

from datetime import datetime
from typing import Any

from app.systems.base.schemas import DotNetModel


class InventoryOverviewResponse(DotNetModel):
    company: str
    currency: str
    filters: dict[str, Any]
    totalActiveProducts: int
    categoriesCount: int
    activeWarehousesCount: int
    totalUnitsOnHand: int
    totalCostValuation: float
    totalRetailValuation: float
    potentialGrossProfit: float
    lowStockProductsCount: int
    outOfStockProductsCount: int


class ProductDetailResponse(DotNetModel):
    id: int
    sku: str
    name: str
    categoryId: int
    categoryName: str
    unit: str
    purchasePrice: float
    sellingPrice: float
    grossMarginPerUnit: float
    reorderLevel: int
    totalStock: int
    isLowStock: bool
    totalCostValuation: float
    totalRetailValuation: float
    currency: str
    isActive: bool
    createdAt: datetime
    totalUnitsSold: int
    totalRevenueGenerated: float
    stockByWarehouse: list[dict[str, Any]] = []


class CategoryItem(DotNetModel):
    id: int
    name: str
    description: str | None = None
    productsCount: int
    totalUnitsOnHand: int
    totalCostValuation: float
    currency: str


class WarehouseItem(DotNetModel):
    id: int
    code: str
    name: str
    location: str | None = None
    managerName: str | None = None
    isActive: bool
    trackedProductsCount: int
    totalUnitsOnHand: int
    totalCostValuation: float
    totalRetailValuation: float
    currency: str


class InventoryValuationResponse(DotNetModel):
    currency: str
    filters: dict[str, Any]
    totalUnitsOnHand: int
    totalCostValuation: float
    totalRetailValuation: float
    potentialMargin: float
    byWarehouse: list[dict[str, Any]] = []
    byCategory: list[dict[str, Any]] = []
