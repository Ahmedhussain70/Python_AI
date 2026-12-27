from __future__ import annotations

from typing import Any

from app.infrastructure.http.client import SharedHTTPClient


class BaseSystemClient:
    """Base client for external systems receiving the shared HTTP client via DI."""

    def __init__(self, http_client: SharedHTTPClient) -> None:
        self._http = http_client

    async def _get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> Any:
        return await self._http.get(
            path,
            params=params,
            access_token=access_token,
            response_language=response_language,
        )

    async def _post(
        self,
        path: str,
        json_body: Any = None,
        params: dict[str, Any] | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> Any:
        return await self._http.post(
            path,
            json_body=json_body,
            params=params,
            access_token=access_token,
            response_language=response_language,
        )
