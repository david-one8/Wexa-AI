from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Query

from app.routers.deps import ScopesDep, ServiceRepoDep
from app.schemas.common import envelope

router = APIRouter(prefix="/services", tags=["services"])


def _service_id(slug: str) -> str:
    return "svc_" + slug.replace("-", "_")


@router.get("")
def list_services(repo: ServiceRepoDep) -> dict[str, Any]:
    result = repo.leaderboard()
    return envelope(
        {"items": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )


@router.get("/{slug}")
def get_service(slug: str, repo: ServiceRepoDep, scopes: ScopesDep) -> dict[str, Any]:
    result = repo.profile(_service_id(slug), scopes)
    return envelope(
        result.records[0],
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=1,
        cached=result.cached,
    )


@router.get("/{slug}/dependencies")
def dependencies(
    slug: str,
    repo: ServiceRepoDep,
    scopes: ScopesDep,
    versionId: Annotated[str | None, Query(max_length=200)] = None,
) -> dict[str, Any]:
    if versionId:
        result = repo.version_children(versionId, scopes)
    else:
        result = repo.dependencies(_service_id(slug), scopes)
    return envelope(
        {"items": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )


@router.get("/{slug}/advisories")
def service_advisories(
    slug: str, repo: ServiceRepoDep, scopes: ScopesDep
) -> dict[str, Any]:
    service_id = _service_id(slug)
    result = repo.advisories(service_id, scopes)
    diff = repo.scope_diff(service_id)
    return envelope(
        {"items": result.records, "scopeDiff": diff.first or {}},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )
