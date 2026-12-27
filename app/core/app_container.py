from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from app.ai.providers.factory import AIProviderFactory
from app.ai.rag.knowledge_service import KnowledgeService
from app.ai.workflows.question_workflow import QuestionWorkflow
from app.core.config import Settings, settings as default_settings
from app.infrastructure.cache.cache_service import CacheService
from app.infrastructure.cache.redis_client import RedisClientManager
from app.infrastructure.http.client import SharedHTTPClient
from app.infrastructure.vector_store.chroma_store import ChromaVectorStore
from app.infrastructure.vector_store.embedding import EmbeddingService
from app.services.accounting_service import AccountingService
from app.services.inventory_service import InventoryService
from app.services.orders_service import OrdersService
from app.services.system_overview_service import SystemOverviewService
from app.services.tool_registry import ToolRegistry
from app.systems.accounting.client import AccountingClient
from app.systems.ai_context.client import AIContextClient
from app.systems.inventory.client import InventoryClient
from app.systems.orders.client import OrdersClient


@dataclass
class AppContainer:
    """Composition root wiring infrastructure, system clients, services, and AI workflows."""

    settings: Settings
    http_client: SharedHTTPClient
    redis_manager: RedisClientManager
    cache_service: CacheService
    embedding_service: EmbeddingService
    vector_store: ChromaVectorStore
    knowledge_service: KnowledgeService
    accounting_client: AccountingClient
    inventory_client: InventoryClient
    orders_client: OrdersClient
    ai_context_client: AIContextClient
    accounting_service: AccountingService
    inventory_service: InventoryService
    orders_service: OrdersService
    system_overview_service: SystemOverviewService
    tool_registry: ToolRegistry
    ai_provider_factory: AIProviderFactory
    question_workflow: QuestionWorkflow

    async def startup(self) -> None:
        await self.http_client.startup()
        await self.redis_manager.startup()

    async def shutdown(self) -> None:
        await self.http_client.close()
        await self.redis_manager.close()


def build_container(cfg: Settings | None = None) -> AppContainer:
    """Construct the full dependency graph without creating ad-hoc clients in services or routes."""
    app_settings = cfg or default_settings

    http_client = SharedHTTPClient(
        base_url=app_settings.effective_api_base_url,
        timeout=app_settings.effective_api_timeout,
        verify_ssl=app_settings.dotnet_api_verify_ssl,
        default_token=app_settings.dotnet_api_token,
        max_retries=app_settings.http_max_retries,
        retry_backoff_seconds=app_settings.http_retry_backoff_seconds,
        max_connections=app_settings.http_max_connections,
        max_keepalive_connections=app_settings.http_max_keepalive_connections,
        system_label=".NET API",
    )
    redis_manager = RedisClientManager(app_settings.redis_url)
    cache_service = CacheService(
        redis_manager,
        max_memory_entries=app_settings.memory_cache_max_entries,
    )
    embedding_service = EmbeddingService(app_settings.embedding_model)
    vector_store = ChromaVectorStore(
        chroma_path=app_settings.chroma_path,
        embedding_service=embedding_service,
        default_top_k=app_settings.vector_top_k,
    )
    knowledge_service = KnowledgeService(vector_store)

    # Independent external system clients sharing one injected HTTP transport
    accounting_client = AccountingClient(http_client)
    inventory_client = InventoryClient(http_client)
    orders_client = OrdersClient(http_client)
    ai_context_client = AIContextClient(http_client)

    # Business domain services
    accounting_service = AccountingService(accounting_client)
    inventory_service = InventoryService(inventory_client)
    orders_service = OrdersService(orders_client)
    system_overview_service = SystemOverviewService(ai_context_client)

    # AI layer components
    tool_registry = ToolRegistry(
        settings=app_settings,
        accounting_service=accounting_service,
        system_overview_service=system_overview_service,
        http_client=http_client,
    )
    ai_provider_factory = AIProviderFactory(app_settings)
    question_workflow = QuestionWorkflow(
        settings=app_settings,
        provider_factory=ai_provider_factory,
        knowledge_service=knowledge_service,
        cache_service=cache_service,
        tool_registry=tool_registry,
    )

    return AppContainer(
        settings=app_settings,
        http_client=http_client,
        redis_manager=redis_manager,
        cache_service=cache_service,
        embedding_service=embedding_service,
        vector_store=vector_store,
        knowledge_service=knowledge_service,
        accounting_client=accounting_client,
        inventory_client=inventory_client,
        orders_client=orders_client,
        ai_context_client=ai_context_client,
        accounting_service=accounting_service,
        inventory_service=inventory_service,
        orders_service=orders_service,
        system_overview_service=system_overview_service,
        tool_registry=tool_registry,
        ai_provider_factory=ai_provider_factory,
        question_workflow=question_workflow,
    )


def get_container(request: Request) -> AppContainer:
    return request.app.state.container


def get_accounting_service(request: Request) -> AccountingService:
    return get_container(request).accounting_service


def get_inventory_service(request: Request) -> InventoryService:
    return get_container(request).inventory_service


def get_orders_service(request: Request) -> OrdersService:
    return get_container(request).orders_service


def get_system_overview_service(request: Request) -> SystemOverviewService:
    return get_container(request).system_overview_service


def get_cache_service(request: Request) -> CacheService:
    return get_container(request).cache_service


def get_knowledge_service(request: Request) -> KnowledgeService:
    return get_container(request).knowledge_service


def get_question_workflow(request: Request) -> QuestionWorkflow:
    return get_container(request).question_workflow
