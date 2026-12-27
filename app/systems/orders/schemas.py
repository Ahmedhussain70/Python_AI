from __future__ import annotations

from datetime import datetime
from typing import Any

from app.systems.base.schemas import DotNetModel


class OrdersOverviewResponse(DotNetModel):
    company: str
    currency: str
    period: dict[str, Any]
    sales: dict[str, Any]
    purchases: dict[str, Any]
    returns: dict[str, Any]


class OrderDetailResponse(DotNetModel):
    id: int
    orderNumber: str
    orderDate: datetime
    dueDate: datetime | None = None
    status: str
    paymentStatus: str
    subTotal: float
    discountAmount: float
    taxAmount: float
    totalAmount: float
    paidAmount: float
    balanceDue: float
    currency: str
    notes: str | None = None
    customer: dict[str, Any]
    warehouse: dict[str, Any]
    items: list[dict[str, Any]] = []
    payments: list[dict[str, Any]] = []
    returns: list[dict[str, Any]] = []


class OrderStatusSummaryResponse(DotNetModel):
    currency: str
    period: dict[str, Any]
    salesOrdersByStatus: list[dict[str, Any]] = []
    salesOrdersByPaymentStatus: list[dict[str, Any]] = []
    purchaseOrdersByStatus: list[dict[str, Any]] = []


class MonthlySalesResponse(DotNetModel):
    currency: str
    period: dict[str, Any]
    monthsCount: int
    months: list[dict[str, Any]] = []
