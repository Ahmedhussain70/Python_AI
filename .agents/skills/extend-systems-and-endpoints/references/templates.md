# Module Templates for Systems, Services, Routes & Infrastructure

Replace `<name>` / `<Name>` with the domain or infrastructure name (e.g., `hr` / `HR`).

## `app/systems/<name>/endpoints.py`

```python
from __future__ import annotations


class <Name>Endpoints:
    """Centralized endpoint paths for the <Name> API."""

    BASE = "/api/<name>"
    ITEMS = f"{BASE}/items"
    ITEM_BY_ID = f"{BASE}/items/{{item_id}}"
```

## `app/systems/<name>/schemas.py`

```python
from __future__ import annotations

from app.systems.base.schemas import DotNetModel


class <Name>ItemResponse(DotNetModel):
    id: int
    name: str
```

## `app/systems/<name>/exceptions.py`

```python
from __future__ import annotations

from app.systems.base.exceptions import SystemDomainError


class <Name>SystemError(SystemDomainError):
    """Raised on <Name> system integration failures."""

    system_name = "<name>"
```

## `app/systems/<name>/client.py`

```python
from __future__ import annotations

from typing import Any

from app.systems.<name>.endpoints import <Name>Endpoints
from app.systems.base.client import BaseSystemClient


class <Name>Client(BaseSystemClient):
    """Dedicated HTTP client for <Name> API endpoints."""

    async def get_items(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        access_token: str | None = None,
    ) -> dict[str, Any]:
        return await self._get(
            <Name>Endpoints.ITEMS,
            {"page": page, "pageSize": page_size},
            access_token=access_token,
        )

    async def get_item_by_id(
        self,
        item_id: int,
        *,
        access_token: str | None = None,
    ) -> dict[str, Any]:
        return await self._get(
            <Name>Endpoints.ITEM_BY_ID.format(item_id=item_id),
            access_token=access_token,
        )
```

## `app/systems/<name>/__init__.py`

```python
from app.systems.<name>.client import <Name>Client
from app.systems.<name>.endpoints import <Name>Endpoints
from app.systems.<name>.exceptions import <Name>SystemError

__all__ = [
    "<Name>Client",
    "<Name>Endpoints",
    "<Name>SystemError",
]
```

## `app/services/<name>_service.py`

```python
from __future__ import annotations

from typing import Any

from app.services.pagination import validate_dict
from app.systems.<name>.client import <Name>Client
from app.systems.<name>.schemas import <Name>ItemResponse
from app.systems.base.schemas import PaginatedResponse


class <Name>Service:
    """Business domain service for <Name>."""

    def __init__(self, client: <Name>Client) -> None:
        self._client = client

    async def get_items(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        access_token: str | None = None,
    ) -> dict[str, Any]:
        data = await self._client.get_items(
            page=page, page_size=page_size, access_token=access_token
        )
        return validate_dict(PaginatedResponse, data)

    async def get_item_by_id(
        self,
        item_id: int,
        *,
        access_token: str | None = None,
    ) -> dict[str, Any]:
        data = await self._client.get_item_by_id(item_id=item_id, access_token=access_token)
        return validate_dict(<Name>ItemResponse, data)
```

## `app/api/v1/<name>_routes.py`

```python
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.app_container import get_<name>_service
from app.services.<name>_service import <Name>Service

router = APIRouter(tags=["<Name>"])


# Declare static paths before dynamic /{item_id} paths.
@router.get("/items")
async def get_items(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: <Name>Service = Depends(get_<name>_service),
):
    return await service.get_items(page=page, page_size=page_size)


@router.get("/items/{item_id}")
async def get_item_by_id(
    item_id: int,
    service: <Name>Service = Depends(get_<name>_service),
):
    return await service.get_item_by_id(item_id=item_id)
```

## `app/infrastructure/<capability>/client.py` (Strictly Outside `app/core/`)

Place all drivers, SDK clients, connection pools, and lifecycle logic inside `app/infrastructure/<capability>/` — never inside `app/core/`.

```python
from __future__ import annotations


class <Capability>ClientManager:
    """Manages lifecycle of the <capability> infrastructure client."""

    def __init__(self, dsn_or_url: str) -> None:
        self._dsn = dsn_or_url
        self._client = None

    async def startup(self) -> None:
        if self._client is None:
            # Initialize connection/pool here
            pass

    async def get_client(self):
        if self._client is None:
            await self.startup()
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            # Close connection/pool gracefully here
            self._client = None
```
