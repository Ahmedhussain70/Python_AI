from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base application exception carrying a safe HTTP status code and message."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 500,
        error_code: str = "app_error",
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details


class ConfigurationError(AppError):
    """Raised when a required service or AI provider configuration is missing/invalid."""

    def __init__(self, message: str, *, error_code: str = "configuration_error") -> None:
        super().__init__(message, status_code=503, error_code=error_code)


class ExternalSystemError(AppError):
    """Base exception for failures communicating with any external system."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        endpoint: str = "",
        payload: Any = None,
        system: str = "external",
        error_code: str = "external_system_error",
    ) -> None:
        super().__init__(message, status_code=status_code, error_code=error_code, details=payload)
        self.endpoint = endpoint
        self.payload = payload
        self.system = system


def register_exception_handlers(app: FastAPI) -> None:
    """Register standardized JSON exception handlers on the FastAPI app."""

    @app.exception_handler(ExternalSystemError)
    async def external_system_error_handler(_request: Request, exc: ExternalSystemError):
        content: dict[str, Any] = {
            "detail": exc.message,
            "endpoint": exc.endpoint,
        }
        if exc.payload is not None:
            content["upstream"] = exc.payload
        return JSONResponse(status_code=exc.status_code, content=content)

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError):
        content: dict[str, Any] = {
            "detail": exc.message,
            "error_code": exc.error_code,
        }
        if exc.details is not None:
            content["details"] = exc.details
        return JSONResponse(status_code=exc.status_code, content=content)

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "error_code": "internal_error"},
        )
