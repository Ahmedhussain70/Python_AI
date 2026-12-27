from __future__ import annotations

from typing import Any

from app.core.exceptions import ExternalSystemError


class HTTPClientError(ExternalSystemError):
    """Base exception raised by the shared HTTP client."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        endpoint: str = "",
        payload: Any = None,
        system: str = "http",
        error_code: str = "http_client_error",
    ) -> None:
        super().__init__(
            message,
            status_code=status_code,
            endpoint=endpoint,
            payload=payload,
            system=system,
            error_code=error_code,
        )


class HTTPConnectionError(HTTPClientError):
    """Raised when an upstream API cannot be reached or times out."""


class HTTPErrorResponse(HTTPClientError):
    """Raised when an upstream API responds with HTTP 4xx/5xx."""


class HTTPInvalidResponseError(HTTPClientError):
    """Raised when an upstream API returns invalid or non-JSON content."""
