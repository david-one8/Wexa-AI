from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Query

from app.routers.deps import RiskRepoDep
from app.schemas.common import envelope

router = APIRouter(prefix="/risk", tags=["risk"])

TIERS = {"critical", "high", "standard"}
SEVERITIES = {"critical", "high", "moderate", "low"}
LICENSE_CATEGORIES = {
    "permissive",
    "weak-copyleft",
    "strong-copyleft",
    "proprietary",
    "unknown",
}


def _whitelist(value: str, allowed: set[str]) -> list[str]:
    """Values reach a query parameter, so only known members survive."""
    parts = sorted({p.strip() for p in value.split(",") if p.strip()})
    kept = [p for p in parts if p in allowed]
    return kept or sorted(allowed)


@router.get("/maintainers")
def bus_factor(
    repo: RiskRepoDep,
    tiers: Annotated[str, Query(max_length=60)] = "critical,high",
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict[str, Any]:
    result = repo.bus_factor(_whitelist(tiers, TIERS), limit)
    return envelope(
        {"items": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )


@router.get("/licenses")
def licenses(
    repo: RiskRepoDep,
    categories: Annotated[str, Query(max_length=120)] = "strong-copyleft",
    limit: Annotated[int, Query(ge=1, le=200)] = 60,
) -> dict[str, Any]:
    result = repo.license_contamination(_whitelist(categories, LICENSE_CATEGORIES), limit)
    return envelope(
        {"items": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )


@router.get("/choke-points")
def choke_points(
    repo: RiskRepoDep,
    severities: Annotated[str, Query(max_length=60)] = "critical,high",
    limit: Annotated[int, Query(ge=1, le=50)] = 15,
) -> dict[str, Any]:
    result = repo.choke_points(_whitelist(severities, SEVERITIES), limit)
    return envelope(
        {"items": result.records},
        query_name=result.query_name,
        elapsed_ms=result.elapsed_ms,
        row_count=len(result.records),
        cached=result.cached,
    )
