"""App entry point. Builds the app and mounts modules by convention. Do not add routes here."""
import logging
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.deps import get_config_service, get_engine
from app.core.errors import install_error_handlers
from app.core.idempotency import IdempotencyMiddleware
from app.core.logging import setup_logging
from app.core.module_loader import API_PREFIX, mount_modules
from app.core.security_headers import SecurityHeaders
from app.core.settings import Settings, get_settings
from app.core.startup_guard import check_startup
from app.core.static import SinglePageApp
from app.db.session import warm_pool
from app.jobs.background import worker

log = logging.getLogger(__name__)
DEV_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]  # the Vite dev server


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Modules register startup/shutdown work (for example MCP session managers) in app.state.module_lifespans.
    async with AsyncExitStack() as stack:
        for factory in app.state.module_lifespans:
            await stack.enter_async_context(factory())
        engine = get_engine()
        if engine is not None:
            opened = warm_pool(engine, app.state.settings.db_pool_size)
            log.info("database connection pool ready (%s connections open)", opened)
            if app.state.settings.run_worker:
                await stack.enter_async_context(worker(engine, get_config_service()))
        try:
            yield
        finally:
            if engine is not None:
                engine.dispose()  # close the pooled connections
                log.info("database connection pool closed")


def create_app(module_packages: tuple[str, ...] = ("app.modules",), settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging(settings.log_level)
    check_startup(settings)  # production refuses Fake and mock adapters
    production = settings.app_profile == "production"
    docs = {"docs_url": None, "redoc_url": None, "openapi_url": None} if production else {}  # no API map in production
    app = FastAPI(title="FieldServe AI", version="0.1.0", lifespan=lifespan, **docs)
    app.state.module_lifespans = []
    app.state.settings = settings
    install_error_handlers(app)
    if not settings.database_url and not settings.allow_fixtures:
        @app.middleware("http")
        async def needs_database(request: Request, call_next):
            """No sample data at run time: without a database only the health check answers."""
            path = request.url.path
            if path.startswith((API_PREFIX, "/mcp")) and not path.endswith("/health"):
                return JSONResponse({"title": "Service Unavailable", "status": 503,
                                     "detail": "No database. Start the application with: uv run python -m app"},
                                    status_code=503, media_type="application/problem+json")
            return await call_next(request)
    if settings.database_url:
        app.add_middleware(IdempotencyMiddleware, settings=settings, prefix=API_PREFIX, engine_of=get_engine)
    app.add_middleware(SecurityHeaders, production=production)
    origins = settings.cors_origins
    if origins is None:
        origins = [] if settings.app_profile == "production" else DEV_ORIGINS
    if origins:  # credentials are needed for the httpOnly refresh cookie
        app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                           allow_methods=["*"], allow_headers=["*"])

    health = APIRouter(tags=["health"])

    @health.get("/health", operation_id="getHealth")
    def get_health() -> dict:
        engine = get_engine()
        if engine is None:
            return {"status": "ok"}  # development without a database
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return {"status": "degraded", "database": "unreachable"}
        return {"status": "ok", "database": "connected"}

    app.include_router(health)  # /health for probes
    app.include_router(health, prefix=API_PREFIX, include_in_schema=False)  # /api/v1/health as in the contract
    mount_modules(app, module_packages, settings)
    if settings.frontend_dist:  # last, so every API route and MCP mount wins over the app's own paths
        app.mount("/", SinglePageApp(Path(settings.frontend_dist)), name="frontend")
    return app


app = create_app()
