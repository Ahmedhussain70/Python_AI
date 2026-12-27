from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import Settings, settings as default_settings
from app.core.app_container import AppContainer, build_container
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def create_app(
    *,
    cfg: Settings | None = None,
    container: AppContainer | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application using dependency injection."""
    app_settings = cfg or default_settings
    configure_logging(app_settings.log_level)
    app_container = container or build_container(app_settings)

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI):
        await fastapi_app.state.container.startup()
        try:
            yield
        finally:
            await fastapi_app.state.container.shutdown()

    fastapi_app = FastAPI(title=app_settings.app_name, lifespan=lifespan)
    fastapi_app.state.container = app_container

    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(fastapi_app)
    fastapi_app.include_router(api_router)

    fastapi_app.mount(
        "/static",
        StaticFiles(directory=str(FRONTEND_DIR), check_dir=False),
        name="static",
    )

    @fastapi_app.get("/", include_in_schema=False)
    async def serve_frontend():
        index_path = FRONTEND_DIR / "index.html"
        if not index_path.is_file():
            raise HTTPException(status_code=404, detail="Frontend index.html not found")
        return FileResponse(index_path)

    return fastapi_app


app = create_app()
