from __future__ import annotations

from app.systems.base.exceptions import SystemDomainError


class OrdersSystemError(SystemDomainError):
    """Raised on Orders system integration failures."""

    system_name = "orders"
