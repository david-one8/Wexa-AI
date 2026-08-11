from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query

from app.routers.deps import PackageRepoDep
from app.schemas.common import envelope

router = APIRouter(prefix="/packages", tags=["packages"])


@router.get("")
def list_packages(
    repo: PackageRepoDep,
    q: Annotated[str | None, Query(max_length=120)] = None,
    ecosystem: Annotated[Literal["npm", "pypi"] | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    pageSize: Annotated[int, Query(ge=1, le=200)] = 50,
) -> dict[str, Any]:
    skip = (page - 1) * pageSize
    result = repo.list(q=q, ecosystem=ecosystem, skip=skip, limit=pageSize)
    total = repo.count(q=q, ecosystem=ecosystem)
    return envelope(
        {"items": result.records, "total": total, "page": page, "pageSize": pageSize},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        truncated=total > skip + len(result.records),
    )


@router.get("/{package_id:path}/dependents")
def dependents(package_id: str, repo: PackageRepoDep) -> dict[str, Any]:
    result = repo.dependents(package_id)
    return envelope(
        {"items": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )


@router.get("/{package_id:path}/co-occurring")
def co_occurring(
    package_id: str,
    repo: PackageRepoDep,
    minShared: Annotated[int, Query(ge=1, le=42)] = 2,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict[str, Any]:
    result = repo.co_occurring(package_id, minShared, limit)
    return envelope(
        {"items": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )


@router.get("/{package_id:path}")
def get_package(package_id: str, repo: PackageRepoDep) -> dict[str, Any]:
    result = repo.detail(package_id)
    return envelope(
        result.records[0],
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=1,
        cached=result.cached,
    )
