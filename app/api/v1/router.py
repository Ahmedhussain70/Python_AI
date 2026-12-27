from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.accounting_routes import router as accounting_router
from app.api.v1.ai_routes import ai_context_router, ask_router
from app.api.v1.health_routes import router as health_router
from app.api.v1.inventory_routes import router as inventory_router
from app.api.v1.orders_routes import router as orders_router

v1_router = APIRouter()
v1_router.include_router(health_router)
v1_router.include_router(ask_router)
v1_router.include_router(accounting_router, prefix="/accounting")
v1_router.include_router(inventory_router, prefix="/inventory")
v1_router.include_router(orders_router, prefix="/orders")
v1_router.include_router(ai_context_router, prefix="/ai")
