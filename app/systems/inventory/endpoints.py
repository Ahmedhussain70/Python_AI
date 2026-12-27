from __future__ import annotations


class InventoryEndpoints:
    """Centralized endpoint paths for the Inventory API."""

    BASE = "/api/inventory"
    OVERVIEW = f"{BASE}/overview"
    PRODUCTS = f"{BASE}/products"
    PRODUCT_BY_ID = f"{BASE}/products/{{product_id}}"
    CATEGORIES = f"{BASE}/categories"
    WAREHOUSES = f"{BASE}/warehouses"
    STOCK_LEVELS = f"{BASE}/stock-levels"
    STOCK_MOVEMENTS = f"{BASE}/stock-movements"
    LOW_STOCK = f"{BASE}/low-stock"
    VALUATION = f"{BASE}/valuation"
    TOP_SELLING_PRODUCTS = f"{BASE}/top-selling-products"
    SLOW_MOVING_PRODUCTS = f"{BASE}/slow-moving-products"
