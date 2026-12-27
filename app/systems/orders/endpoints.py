from __future__ import annotations


class OrdersEndpoints:
    """Centralized endpoint paths for the Orders API."""

    BASE = "/api/orders"
    ORDERS = BASE
    ORDER_BY_ID = f"{BASE}/{{order_id}}"
    OVERVIEW = f"{BASE}/overview"
    SALES = f"{BASE}/sales"
    PURCHASES = f"{BASE}/purchases"
    TOP_CUSTOMERS = f"{BASE}/top-customers"
    ORDER_STATUS_SUMMARY = f"{BASE}/order-status-summary"
    MONTHLY_SALES = f"{BASE}/monthly-sales"
    RETURNS = f"{BASE}/returns"
    UNPAID_ORDERS = f"{BASE}/unpaid-orders"
