from __future__ import annotations

from app.systems.base.exceptions import SystemDomainError


class InventorySystemError(SystemDomainError):
    """Raised on Inventory system integration failures."""

    system_name = "inventory"
