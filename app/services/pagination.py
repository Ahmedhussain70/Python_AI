from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable, TypeVar

from pydantic import BaseModel

TModel = TypeVar("TModel", bound=BaseModel)


def validate_dict(model_cls: type[TModel], data: dict[str, Any]) -> dict[str, Any]:
    """Validate response structure via Pydantic while preserving exact upstream JSON values."""
    model_cls.model_validate(data)
    return data


def validate_list(model_cls: type[TModel], items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate list items via Pydantic while preserving exact upstream JSON values."""
    for item in items:
        model_cls.model_validate(item)
    return items


async def fetch_all_pages(
    fetch_page: Callable[..., Awaitable[dict[str, Any]]],
    *,
    page_size: int = 50,
    max_pages: int = 5,
    **kwargs: Any,
) -> dict[str, Any]:
    """Fetch bounded paginated slices concurrently without pulling the entire dataset."""
    first = await fetch_page(page=1, page_size=page_size, **kwargs)
    items = list(first.get("items", []))
    total_pages = min(int(first.get("totalPages", 1)), max_pages)

    if total_pages > 1:
        tasks = [
            fetch_page(page=page_num, page_size=page_size, **kwargs)
            for page_num in range(2, total_pages + 1)
        ]
        pages = await asyncio.gather(*tasks)
        for page_data in pages:
            items.extend(page_data.get("items", []))

    return {
        "totalCount": first.get("totalCount", len(items)),
        "fetchedCount": len(items),
        "pagesFetched": total_pages,
        "totalPagesAvailable": first.get("totalPages", 1),
        "items": items,
    }
