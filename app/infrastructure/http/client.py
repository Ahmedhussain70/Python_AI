from __future__ import annotations

import asyncio
import logging
import time
from datetime import date, datetime
from typing import Any
from urllib.parse import urlparse

import httpx

from app.core.error_messages import get_user_error_message, normalize_language
from app.infrastructure.http.exceptions import (
    HTTPConnectionError,
    HTTPErrorResponse,
    HTTPInvalidResponseError,
)

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS_CODES = frozenset({502, 503, 504})


def normalize_base_url(raw_url: str) -> str:
    """Normalize configured base URL so endpoint paths always start at host root."""
    base = (raw_url or "http://localhost:5085").strip().rstrip("/")
    if base.lower().endswith("/api"):
        base = base[:-4]
    return base


def resolve_verify_ssl(base_url: str, configured: bool | None) -> bool:
    """Disable SSL verification by default only for local development hosts."""
    if configured is not None:
        return configured
    hostname = (urlparse(base_url).hostname or "").lower()
    return hostname not in {"localhost", "127.0.0.1", "::1"}


def clean_query_params(params: dict[str, Any] | None) -> dict[str, Any]:
    """Strip None values and serialize dates/datetimes/booleans for query strings."""
    if not params:
        return {}
    cleaned: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, (datetime, date)):
            cleaned[key] = value.isoformat()
        elif isinstance(value, bool):
            cleaned[key] = "true" if value else "false"
        else:
            cleaned[key] = value
    return cleaned


def validate_api_path(path: str) -> None:
    """Reject empty, relative, or traversal-containing API paths."""
    if not path or not path.startswith("/") or ".." in path:
        raise ValueError(f"Invalid API path: {path}")


class SharedHTTPClient:
    """Shared async HTTP transport injected into every external system client."""

    def __init__(
        self,
        base_url: str,
        *,
        timeout: float = 30.0,
        verify_ssl: bool | None = None,
        default_token: str = "",
        default_headers: dict[str, str] | None = None,
        max_retries: int = 2,
        retry_backoff_seconds: float = 0.25,
        max_connections: int = 50,
        max_keepalive_connections: int = 20,
        system_label: str = "external API",
    ) -> None:
        self._base_url = normalize_base_url(base_url)
        self._timeout_seconds = float(timeout)
        self._verify_ssl = resolve_verify_ssl(self._base_url, verify_ssl)
        self._default_token = (default_token or "").strip()
        self._default_headers = {"Accept": "application/json", **(default_headers or {})}
        self._max_retries = max(0, int(max_retries))
        self._retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))
        self._max_connections = max_connections
        self._max_keepalive_connections = max_keepalive_connections
        self._system_label = system_label
        self._client: httpx.AsyncClient | None = None

    @property
    def base_url(self) -> str:
        return self._base_url

    def _build_client(self) -> httpx.AsyncClient:
        timeout = httpx.Timeout(
            timeout=self._timeout_seconds,
            connect=min(10.0, self._timeout_seconds),
        )
        limits = httpx.Limits(
            max_keepalive_connections=self._max_keepalive_connections,
            max_connections=self._max_connections,
        )
        return httpx.AsyncClient(
            base_url=self._base_url,
            timeout=timeout,
            limits=limits,
            verify=self._verify_ssl,
            follow_redirects=True,
            headers=self._default_headers,
        )

    async def startup(self) -> None:
        """Initialize the pooled AsyncClient if not already open."""
        if self._client is None or self._client.is_closed:
            self._client = self._build_client()
            logger.info("SharedHTTPClient initialized for %s (verify_ssl=%s)", self._base_url, self._verify_ssl)

    async def close(self) -> None:
        """Gracefully close the pooled AsyncClient."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
            logger.info("SharedHTTPClient closed for %s", self._base_url)

    def get_client(self) -> httpx.AsyncClient:
        """Return the active AsyncClient, creating it lazily if needed."""
        if self._client is None or self._client.is_closed:
            self._client = self._build_client()
        return self._client

    def _build_request_headers(
        self,
        *,
        access_token: str | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, str]:
        headers: dict[str, str] = {}
        if extra_headers:
            headers.update(extra_headers)
        token = (access_token or self._default_token or "").strip()
        if token and not any(k.lower() == "authorization" for k in headers):
            headers["Authorization"] = token if token.lower().startswith("bearer ") else f"Bearer {token}"
        return headers

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        access_token: str | None = None,
        headers: dict[str, str] | None = None,
        retry: bool | None = None,
        response_language: str = "en",
    ) -> Any:
        """Execute an HTTP request with unified error handling, safe logging, and optional retries."""
        validate_api_path(path)
        lang = normalize_language(response_language)
        http_method = method.upper()
        should_retry = (http_method == "GET") if retry is None else retry
        max_attempts = (self._max_retries + 1) if should_retry else 1

        client = self.get_client()
        query = clean_query_params(params) if params else None
        req_headers = self._build_request_headers(access_token=access_token, extra_headers=headers)

        last_exc: Exception | None = None
        for attempt in range(1, max_attempts + 1):
            started = time.perf_counter()
            try:
                response = await client.request(
                    http_method,
                    path,
                    params=query,
                    json=json_body,
                    headers=req_headers or None,
                )
            except httpx.TimeoutException as exc:
                last_exc = exc
                elapsed_ms = (time.perf_counter() - started) * 1000
                logger.warning(
                    "HTTP timeout method=%s path=%s attempt=%d/%d elapsed_ms=%.1f",
                    http_method, path, attempt, max_attempts, elapsed_ms,
                )
                if attempt < max_attempts:
                    await asyncio.sleep(self._retry_backoff_seconds * (2 ** (attempt - 1)))
                    continue
                raise HTTPConnectionError(
                    get_user_error_message("upstream_timeout", lang),
                    status_code=504,
                    endpoint=path,
                    error_code="upstream_timeout",
                ) from exc
            except httpx.ConnectError as exc:
                last_exc = exc
                elapsed_ms = (time.perf_counter() - started) * 1000
                logger.warning(
                    "HTTP connect error method=%s path=%s attempt=%d/%d elapsed_ms=%.1f",
                    http_method, path, attempt, max_attempts, elapsed_ms,
                )
                if attempt < max_attempts:
                    await asyncio.sleep(self._retry_backoff_seconds * (2 ** (attempt - 1)))
                    continue
                raise HTTPConnectionError(
                    get_user_error_message("upstream_unavailable", lang),
                    status_code=503,
                    endpoint=path,
                    error_code="upstream_unavailable",
                ) from exc
            except httpx.RequestError as exc:
                elapsed_ms = (time.perf_counter() - started) * 1000
                logger.warning(
                    "HTTP request error method=%s path=%s elapsed_ms=%.1f error=%s",
                    http_method, path, elapsed_ms, type(exc).__name__,
                )
                raise HTTPConnectionError(
                    get_user_error_message("upstream_network_error", lang),
                    status_code=502,
                    endpoint=path,
                    error_code="upstream_network_error",
                ) from exc

            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.debug(
                "HTTP response method=%s path=%s status=%d elapsed_ms=%.1f attempt=%d",
                http_method, path, response.status_code, elapsed_ms, attempt,
            )

            if should_retry and response.status_code in _RETRYABLE_STATUS_CODES and attempt < max_attempts:
                logger.warning(
                    "Retryable HTTP status method=%s path=%s status=%d attempt=%d/%d",
                    http_method, path, response.status_code, attempt, max_attempts,
                )
                await asyncio.sleep(self._retry_backoff_seconds * (2 ** (attempt - 1)))
                continue

            if response.status_code >= 400:
                payload: Any = None
                try:
                    payload = response.json()
                except ValueError:
                    payload = response.text or None

                detail = get_user_error_message(
                    "upstream_http_error", lang, status_code=response.status_code
                )
                if isinstance(payload, dict) and payload.get("message"):
                    detail = str(payload["message"])

                raise HTTPErrorResponse(
                    detail,
                    status_code=response.status_code,
                    endpoint=path,
                    payload=payload,
                    error_code="upstream_http_error",
                )

            try:
                return response.json()
            except ValueError as exc:
                raise HTTPInvalidResponseError(
                    get_user_error_message("upstream_invalid_json", lang),
                    status_code=502,
                    endpoint=path,
                    error_code="upstream_invalid_json",
                ) from exc

        raise HTTPConnectionError(
            get_user_error_message("upstream_retry_failed", lang),
            status_code=502,
            endpoint=path,
            error_code="upstream_retry_failed",
        ) from last_exc

    async def get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        *,
        access_token: str | None = None,
        headers: dict[str, str] | None = None,
        response_language: str = "en",
    ) -> Any:
        return await self.request(
            "GET",
            path,
            params=params,
            access_token=access_token,
            headers=headers,
            response_language=response_language,
        )

    async def post(
        self,
        path: str,
        json_body: Any = None,
        *,
        params: dict[str, Any] | None = None,
        access_token: str | None = None,
        headers: dict[str, str] | None = None,
        response_language: str = "en",
    ) -> Any:
        return await self.request(
            "POST",
            path,
            params=params,
            json_body=json_body,
            access_token=access_token,
            headers=headers,
            retry=False,
            response_language=response_language,
        )
