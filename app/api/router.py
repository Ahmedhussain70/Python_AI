from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.v1.accounting_routes import router as accounting_router
from app.api.v1.ai_routes import (
    ai_context_router,
    ask_router,
)
from app.api.v1.health_routes import router as health_router
from app.api.v1.inventory_routes import router as inventory_router
from app.api.v1.orders_routes import router as orders_router
from app.api.v1.router import v1_router
from app.core.app_container import get_system_overview_service
from app.services.system_overview_service import SystemOverviewService

api_router = APIRouter()

# Versioned primary API surface (/api/v1/*)
api_router.include_router(v1_router, prefix="/api/v1")

# Preserved root endpoints used by frontend/app.js and existing clients
api_router.include_router(health_router)
api_router.include_router(ask_router)

# Preserved legacy /api/data/* aliases delegating to identical v1 route handlers
legacy_data_router = APIRouter(prefix="/api/data", include_in_schema=False)


@legacy_data_router.get("/health")
async def legacy_dotnet_health(
    service: SystemOverviewService = Depends(get_system_overview_service),
):
    return await service.get_health()


@legacy_data_router.get("/summary")
async def legacy_data_summary(
    service: SystemOverviewService = Depends(get_system_overview_service),
):
    return await service.get_data_summary()


legacy_data_router.include_router(accounting_router, prefix="/accounting")
legacy_data_router.include_router(inventory_router, prefix="/inventory")
legacy_data_router.include_router(orders_router, prefix="/orders")
legacy_data_router.include_router(ai_context_router, prefix="/ai")

api_router.include_router(legacy_data_router)
