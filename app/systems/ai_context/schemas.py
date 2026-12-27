from __future__ import annotations

from datetime import datetime
from typing import Any

from app.systems.base.schemas import DotNetModel


class HealthResponse(DotNetModel):
    status: str
    databaseConnected: bool
    company: str
    country: str | None = None
    currency: str
    utcTimestamp: datetime


class DataSummaryResponse(DotNetModel):
    company: str
    country: str
    currency: str
    dataCoverage: dict[str, Any]
    recordCounts: dict[str, int]
    keySnapshot: dict[str, float]


class AccountingContextResponse(DotNetModel):
    company: str
    currency: str
    period: dict[str, Any]
    incomeStatement: dict[str, Any]
    financialPosition: dict[str, Any]
    paymentsSummary: list[dict[str, Any]] = []
    topCustomerReceivables: list[dict[str, Any]] = []
    topSupplierPayables: list[dict[str, Any]] = []
    monthlyFinancialTrend: list[dict[str, Any]] = []


class InventoryContextResponse(DotNetModel):
    company: str
    currency: str
    filters: dict[str, Any]
    valuationSummary: dict[str, Any]
    valuationByWarehouse: list[dict[str, Any]] = []
    valuationByCategory: list[dict[str, Any]] = []
    lowStockAlerts: dict[str, Any]
    topSellingProducts: list[dict[str, Any]] = []
    slowMovingProducts: list[dict[str, Any]] = []
    stockMovementsSummary: list[dict[str, Any]] = []


class OrdersContextResponse(DotNetModel):
    company: str
    currency: str
    filters: dict[str, Any]
    salesSummary: dict[str, Any]
    monthlySalesTrend: list[dict[str, Any]] = []
    purchaseSummary: dict[str, Any]
    monthlyPurchaseTrend: list[dict[str, Any]] = []
    topCustomers: list[dict[str, Any]] = []
    topSuppliers: list[dict[str, Any]] = []
    topUnpaidSalesOrders: list[dict[str, Any]] = []
    salesReturnsSummary: dict[str, Any]
