from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from importlib.metadata import version

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware

from researchos.core.errors import ProblemDetails, register_exception_handlers
from researchos.core.logging import configure_logging
from researchos.core.middleware import RequestContextMiddleware
from researchos.core.resources import Resources
from researchos.core.settings import Settings, get_settings
from researchos.modules.health.router import router as health_router

Lifespan = Callable[[FastAPI], AbstractAsyncContextManager[None]]


def build_lifespan(settings: Settings) -> Lifespan:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        resources = Resources.create(settings)
        app.state.resources = resources
        try:
            yield
        finally:
            await resources.dispose()

    return lifespan


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()
    configure_logging(resolved)

    app = FastAPI(
        title="ResearchOS API",
        version=version("researchos-api"),
        lifespan=build_lifespan(resolved),
        docs_url=None if resolved.is_production else "/docs",
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_allowed_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
        allow_credentials=False,
    )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)
    app.include_router(
        health_router,
        responses={status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ProblemDetails}},
    )
    return app
