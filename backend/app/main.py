"""Ponto de entrada da aplicação FastAPI (monólito modular local)."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.types import Scope

from app.core.config import Settings
from app.core.database import DatabaseManager, get_db
from app.core.exceptions import register_exception_handlers
from app.core.migrations import get_current_revision, run_migrations_up_to_head
from app.modules.accounts.router import router as accounts_router
from app.modules.analytics.router import router as analytics_router
from app.modules.auth.dependencies import require_authenticated
from app.modules.auth.router import router as auth_router
from app.modules.auth.security import LoginRateLimiter, build_auth_runtime
from app.modules.backups.router import router as backups_router
from app.modules.cards.router import router as cards_router
from app.modules.categories.router import router as categories_router
from app.modules.dashboards.router import router as dashboards_router
from app.modules.planning.router import router as planning_router
from app.modules.transactions.router import router as transactions_router


class HealthResponse(BaseModel):
    """Resposta do endpoint de verificação de saúde e schema do banco."""

    status: str
    database: str
    schema_revision: str | None


class ImmutableStaticFiles(StaticFiles):
    """StaticFiles com cache longo e imutável para bundles com hash de build."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


def _mount_frontend_if_built(app: FastAPI, dist_dir: Path) -> None:
    """Serve o build estático do Vue quando disponível (uso zero-config em porta única)."""
    index_file = dist_dir / "index.html"
    if not index_file.is_file():
        return

    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", ImmutableStaticFiles(directory=assets_dir), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Endpoint not found")
        candidate = (dist_dir / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(dist_dir.resolve()):
            return FileResponse(candidate)
        return FileResponse(index_file, headers={"Cache-Control": "no-cache"})


def create_app(settings: Settings | None = None) -> FastAPI:
    """Factory da aplicação FastAPI isolada por configurações (facilita testes e deploy)."""
    app_settings = settings or Settings()
    auth_runtime = build_auth_runtime(app_settings)
    rate_limiter = LoginRateLimiter()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
        app_settings.ensure_directories()
        if app_settings.auto_migrate:
            run_migrations_up_to_head(app_settings.database_path)

        db_manager = DatabaseManager(app_settings.database_path)
        application.state.settings = app_settings
        application.state.auth_runtime = auth_runtime
        application.state.login_rate_limiter = rate_limiter
        application.state.db_manager = db_manager
        try:
            yield
        finally:
            db_manager.dispose()

    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.auth_runtime = auth_runtime
    app.state.login_rate_limiter = rate_limiter

    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)

    @app.get("/api/health", response_model=HealthResponse, tags=["system"])
    def health_check(
        request: Request,
        db: Annotated[Session, Depends(get_db)],
    ) -> HealthResponse:
        db.execute(text("SELECT 1"))
        active_settings: Settings = request.app.state.settings
        revision = get_current_revision(active_settings.database_path)
        return HealthResponse(status="ok", database="ok", schema_revision=revision)

    protected = [Depends(require_authenticated)]
    app.include_router(auth_router, prefix="/api")
    app.include_router(accounts_router, prefix="/api", dependencies=protected)
    app.include_router(categories_router, prefix="/api", dependencies=protected)
    app.include_router(transactions_router, prefix="/api", dependencies=protected)
    app.include_router(analytics_router, prefix="/api", dependencies=protected)
    app.include_router(dashboards_router, prefix="/api", dependencies=protected)
    app.include_router(backups_router, prefix="/api", dependencies=protected)
    app.include_router(planning_router, prefix="/api", dependencies=protected)
    app.include_router(cards_router, prefix="/api", dependencies=protected)
    _mount_frontend_if_built(app, app_settings.frontend_dist_dir)
    return app


app = create_app()
