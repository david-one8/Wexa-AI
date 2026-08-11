from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query

from app.routers.deps import AdvisoryRepoDep, BlastRadiusDep, ScopesDep
from app.schemas.common import envelope
from app.services.upgrade_planner import build_plan

router = APIRouter(prefix="/advisories", tags=["advisories"])


@router.get("")
def list_advisories(
    repo: AdvisoryRepoDep,
    severity: Annotated[Literal["critical", "high", "moderate", "low"] | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=120)] = None,
    exploitOnly: Annotated[bool, Query()] = False,
    page: Annotated[int, Query(ge=1)] = 1,
    pageSize: Annotated[int, Query(ge=1, le=200)] = 50,
) -> dict[str, Any]:
    skip = (page - 1) * pageSize
    result = repo.list(
        severity=severity, q=q, exploit_only=exploitOnly, skip=skip, limit=pageSize
    )
    total = repo.count(severity=severity, q=q, exploit_only=exploitOnly)
    return envelope(
        {"items": result.records, "total": total, "page": page, "pageSize": pageSize},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        truncated=total > skip + len(result.records),
    )


@router.get("/{advisory_id}")
def get_advisory(advisory_id: str, repo: AdvisoryRepoDep) -> dict[str, Any]:
    result = repo.detail(advisory_id)
    return envelope(
        result.records[0],
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=1,
        cached=result.cached,
    )


@router.get("/{advisory_id}/blast-radius")
def blast_radius(
    advisory_id: str, service: BlastRadiusDep, scopes: ScopesDep
) -> dict[str, Any]:
    payload, result = service.compute(advisory_id, scopes)
    return envelope(
        payload,
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        truncated=payload["graph"]["truncated"],
    )


@router.get("/{advisory_id}/upgrade/{version_id:path}")
def upgrade_plan(
    advisory_id: str, version_id: str, repo: AdvisoryRepoDep
) -> dict[str, Any]:
    result = repo.upgrade_path(version_id, advisory_id)
    row = result.first or {}
    return envelope(
        {**row, "plan": build_plan(row)},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )
