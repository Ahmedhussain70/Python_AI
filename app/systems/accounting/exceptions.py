from __future__ import annotations

from app.systems.base.exceptions import SystemDomainError


class AccountingSystemError(SystemDomainError):
    """Raised on Accounting system integration failures."""

    system_name = "accounting"
