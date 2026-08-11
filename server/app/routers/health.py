"""Health endpoint.

Returns 200 when the graph answers, 503 when it does not. The client polls
this after a failure, with backoff, to drive the reconnection experience in
docs/AppFlow.md §3.3.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict

from app.config import Settings, get_settings
from app.db.health import check_database

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    database: str
    code: str
    message: str
    latencyMs: float | None = None
    detail: str | None = None
    environment: str


@router.get("/health", response_model=HealthResponse)
def health(
    response: Response,
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    report = check_database(settings)

    if not report.healthy:
        # 503 for an unreachable instance (the client retries); 500 for a
        # credential or configuration fault (retrying is pointless).
        response.status_code = 503 if report.code == "DB_UNREACHABLE" else 500

    return HealthResponse(
        status="healthy" if report.healthy else "degraded",
        database="up" if report.healthy else "down",
        code=report.code,
        message=report.message,
        latencyMs=report.latency_ms,
        detail=report.detail,
        environment=settings.environment,
    )
