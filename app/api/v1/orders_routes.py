from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Query

from app.core.app_container import get_orders_service
from app.services.orders_service import OrdersService

router = APIRouter(tags=["Orders"])


# Static sub-paths must precede /{order_id}


@router.get("")
async def get_orders_bundle(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    status: str | None = Query(default=None),
    customer_id: int | None = Query(default=None, alias="customerId"),
    supplier_id: int | None = Query(default=None, alias="supplierId"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: OrdersService = Depends(get_orders_service),
):
    """Fetch combined sales, purchase, returns, and unpaid order summaries from .NET."""
    return await service.get_bundle(
        from_date=from_date,
        to_date=to_date,
        status=status,
        customer_id=customer_id,
        supplier_id=supplier_id,
        page=page,
        page_size=page_size,
    )


@router.get("/list")
async def get_orders_list(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    status: str | None = Query(default=None),
    payment_status: str | None = Query(default=None, alias="paymentStatus"),
    customer_id: int | None = Query(default=None, alias="customerId"),
    supplier_id: int | None = Query(default=None, alias="supplierId"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_orders(
        from_date=from_date,
        to_date=to_date,
        status=status,
        payment_status=payment_status,
        customer_id=customer_id,
        supplier_id=supplier_id,
        page=page,
        page_size=page_size,
    )


@router.get("/overview")
async def get_orders_overview(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_overview(from_date=from_date, to_date=to_date)


@router.get("/sales")
async def get_sales_orders(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    status: str | None = Query(default=None),
    payment_status: str | None = Query(default=None, alias="paymentStatus"),
    customer_id: int | None = Query(default=None, alias="customerId"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_sales_orders(
        from_date=from_date,
        to_date=to_date,
        status=status,
        payment_status=payment_status,
        customer_id=customer_id,
        page=page,
        page_size=page_size,
    )


@router.get("/purchases")
async def get_purchase_orders(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    status: str | None = Query(default=None),
    payment_status: str | None = Query(default=None, alias="paymentStatus"),
    supplier_id: int | None = Query(default=None, alias="supplierId"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_purchase_orders(
        from_date=from_date,
        to_date=to_date,
        status=status,
        payment_status=payment_status,
        supplier_id=supplier_id,
        page=page,
        page_size=page_size,
    )


@router.get("/top-customers")
async def get_top_customers(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=10, ge=1, le=30),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_top_customers(
        from_date=from_date,
        to_date=to_date,
        limit=limit,
    )


@router.get("/order-status-summary")
async def get_order_status_summary(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_order_status_summary(from_date=from_date, to_date=to_date)


@router.get("/monthly-sales")
async def get_monthly_sales(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    customer_id: int | None = Query(default=None, alias="customerId"),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_monthly_sales(
        from_date=from_date,
        to_date=to_date,
        customer_id=customer_id,
    )


@router.get("/returns")
async def get_sales_returns(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    customer_id: int | None = Query(default=None, alias="customerId"),
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_sales_returns(
        from_date=from_date,
        to_date=to_date,
        customer_id=customer_id,
        status=status,
        page=page,
        page_size=page_size,
    )


@router.get("/unpaid-orders")
async def get_unpaid_orders(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    customer_id: int | None = Query(default=None, alias="customerId"),
    supplier_id: int | None = Query(default=None, alias="supplierId"),
    order_type: str | None = Query(default="Sales", alias="orderType"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_unpaid_orders(
        from_date=from_date,
        to_date=to_date,
        customer_id=customer_id,
        supplier_id=supplier_id,
        order_type=order_type,
        page=page,
        page_size=page_size,
    )


@router.get("/{order_id}")
async def get_order_by_id(
    order_id: int,
    service: OrdersService = Depends(get_orders_service),
):
    return await service.get_order_by_id(order_id=order_id)
