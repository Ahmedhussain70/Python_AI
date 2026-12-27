from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.app_container import get_cache_service
from app.infrastructure.cache.cache_service import CacheService

router = APIRouter(tags=["System & Cache"])


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/cache/invalidate")
async def cache_invalidate(
    cache_service: CacheService = Depends(get_cache_service),
):
    new_version = await cache_service.invalidate_accounting_cache()
    return {"status": "ok", "cache_version": new_version}
