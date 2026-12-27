from __future__ import annotations

from typing import Any

from app.core.exceptions import ExternalSystemError


class SystemDomainError(ExternalSystemError):
    """Base domain-level exception for an external system integration."""

    system_name: str = "external"

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        endpoint: str = "",
        payload: Any = None,
    ) -> None:
        super().__init__(
            message,
            status_code=status_code,
            endpoint=endpoint,
            payload=payload,
            system=self.system_name,
            error_code=f"{self.system_name}_system_error",
        )
