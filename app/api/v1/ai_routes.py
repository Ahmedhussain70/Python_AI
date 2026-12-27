from __future__ import annotations

import logging
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from app.ai.rag.knowledge_service import KnowledgeService
from app.ai.schemas import AskRequest, IngestRequest
from app.ai.workflows.question_workflow import QuestionWorkflow
from app.core.app_container import (
    get_knowledge_service,
    get_question_workflow,
    get_system_overview_service,
)
from app.core.error_messages import detect_language_from_text, get_user_error_message
from app.core.exceptions import ConfigurationError, ExternalSystemError
from app.services.system_overview_service import SystemOverviewService

logger = logging.getLogger(__name__)

ask_router = APIRouter(tags=["AI Assistant"])
ai_context_router = APIRouter(tags=["AI Context"])


@ask_router.post("/ask")
async def ask(
    request: AskRequest,
    workflow: QuestionWorkflow = Depends(get_question_workflow),
):
    try:
        return await workflow.run(request)
    except (ConfigurationError, ExternalSystemError):
        raise
    except ModuleNotFoundError as exc:
        logger.warning("Missing AI dependency for /ask: %s", exc)
        raise HTTPException(
            status_code=503,
            detail=(
                f"AI dependency '{exc.name}' is not installed yet. "
                "Install requirements.txt when ready to enable /ask, or use "
                "the GET /api/v1/accounting/* endpoints."
            ),
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.warning("AI runtime configuration error on /ask: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Question processing failed")
        lang = detect_language_from_text(request.question)
        raise HTTPException(
            status_code=502,
            detail=get_user_error_message("question_processing_failed", lang),
        ) from exc


@ask_router.post("/knowledge/ingest")
async def knowledge_ingest(
    request: IngestRequest,
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
):
    try:
        return await knowledge_service.ingest_knowledge(
            request.document_id, request.text, request.metadata
        )
    except ModuleNotFoundError as exc:
        logger.warning("Missing vector store dependency for /knowledge/ingest: %s", exc)
        raise HTTPException(
            status_code=503,
            detail=(
                f"Vector store dependency '{exc.name}' is not installed yet. "
                "Install requirements.txt when ready to enable /knowledge/ingest."
            ),
        ) from exc
    except Exception as exc:
        logger.exception("Knowledge ingestion failed")
        raise HTTPException(
            status_code=500,
            detail=f"Knowledge ingestion failed ({type(exc).__name__}).",
        ) from exc


@ai_context_router.get("/health")
async def get_ai_health(
    service: SystemOverviewService = Depends(get_system_overview_service),
):
    """Check .NET API and SQL Server connectivity via /api/ai/health."""
    return await service.get_health()


@ai_context_router.get("/data-summary")
async def get_ai_data_summary(
    service: SystemOverviewService = Depends(get_system_overview_service),
):
    """Fetch high-level record counts and key financial snapshot via /api/ai/data-summary."""
    return await service.get_data_summary()


@ai_context_router.get("/accounting-context")
async def get_ai_accounting_context(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: SystemOverviewService = Depends(get_system_overview_service),
):
    return await service.get_accounting_context(from_date=from_date, to_date=to_date)


@ai_context_router.get("/inventory-context")
async def get_ai_inventory_context(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    category_id: int | None = Query(default=None, alias="categoryId"),
    warehouse_id: int | None = Query(default=None, alias="warehouseId"),
    service: SystemOverviewService = Depends(get_system_overview_service),
):
    return await service.get_inventory_context(
        from_date=from_date,
        to_date=to_date,
        category_id=category_id,
        warehouse_id=warehouse_id,
    )


@ai_context_router.get("/orders-context")
async def get_ai_orders_context(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    customer_id: int | None = Query(default=None, alias="customerId"),
    supplier_id: int | None = Query(default=None, alias="supplierId"),
    service: SystemOverviewService = Depends(get_system_overview_service),
):
    return await service.get_orders_context(
        from_date=from_date,
        to_date=to_date,
        customer_id=customer_id,
        supplier_id=supplier_id,
    )
