"""Understory API.

A read-only explorer over a dependency graph stored in CognoDB.

Layering (enforced by import-linter, see docs/Rules.md §2.1):
    routers/ → services/ → repositories/ → db/
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging, request_id_middleware
from app.db.driver import close_driver, init_driver
from app.queries import warm_cache
from app.routers import advisories, health, meta, packages, risk, services

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level, settings.environment)

    log.info(
        "app.starting",
        environment=settings.environment,
        uri=settings.redacted_uri,
        max_depth=settings.max_traversal_depth,
    )

    # Does not raise if the instance is asleep — the API boots and serves a
    # truthful 503 instead of crash-looping. See docs/Rules.md §6.4.
    init_driver(settings)

    # A missing or renamed query file fails on boot, not on the first
    # request that happens to need it.
    log.info("queries.loaded", count=warm_cache())

    yield

    close_driver()
    log.info("app.stopped")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Understory API",
        description="Dependency blast-radius explorer backed by CognoDB.",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.middleware("http")(request_id_middleware)

    # Explicit allow-list. `allow_origins=["*"]` is forbidden, including in
    # development. See docs/Rules.md §5.5.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["*"],
        expose_headers=["X-Request-Id", "X-Query-Time"],
    )

    register_error_handlers(app)

    app.include_router(health.router, prefix="/api")
    app.include_router(meta.router, prefix="/api")
    app.include_router(advisories.router, prefix="/api")
    app.include_router(services.router, prefix="/api")
    app.include_router(packages.router, prefix="/api")
    app.include_router(risk.router, prefix="/api")

    return app


app = create_app()
