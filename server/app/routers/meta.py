from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.config import Settings, get_settings
from app.core.errors import QueryNotRegisteredError
from app.queries import registry
from app.routers.deps import GraphRepoDep
from app.schemas.common import envelope

router = APIRouter(tags=["meta"])


@router.get("/meta/stats")
def stats(repo: GraphRepoDep) -> dict[str, Any]:
    result = repo.estate_stats()
    return envelope(
        result.first or {},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=1,
        cached=result.cached,
    )


@router.get("/meta/query/{query_name:path}")
def query_source(
    query_name: str,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, Any]:
    """Display only. There is no execution path from here back to the database."""
    if not settings.expose_query_source:
        raise QueryNotRegisteredError(query_name)
    source = registry().get(query_name)
    if source is None:
        raise QueryNotRegisteredError(query_name)
    return envelope(
        {"name": query_name, "source": source},
        query_name=query_name,
        elapsed_ms=0.0,
        row_count=1,
    )


@router.get("/search")
def search(
    repo: GraphRepoDep,
    q: Annotated[str, Query(min_length=2, max_length=120)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> dict[str, Any]:
    result = repo.search(q, limit)
    return envelope(
        {"items": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )


@router.get("/graph/path")
def shortest_path(
    repo: GraphRepoDep,
    from_: Annotated[str, Query(alias="from", max_length=200)],
    to: Annotated[str, Query(max_length=200)],
    maxDepth: Annotated[int, Query(ge=2, le=8)] = 8,
) -> dict[str, Any]:
    result = repo.shortest_paths(from_, to, maxDepth)
    return envelope(
        {"paths": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )
