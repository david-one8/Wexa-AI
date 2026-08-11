from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ResponseMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    queryName: str
    elapsedMs: float
    rowCount: int
    cached: bool = False
    # True when a LIMIT clipped the result. Drives an explicit
    # "showing 250 of 1,204" notice rather than a silent lie.
    truncated: bool = False


class Envelope(BaseModel, Generic[T]):
    model_config = ConfigDict(extra="forbid")

    data: T
    meta: ResponseMeta


def envelope(
    data: Any,
    *,
    query_name: str,
    elapsed_ms: float,
    row_count: int,
    cached: bool = False,
    truncated: bool = False,
) -> dict[str, Any]:
    return {
        "data": data,
        "meta": {
            "queryName": query_name,
            "elapsedMs": elapsed_ms,
            "rowCount": row_count,
            "cached": cached,
            "truncated": truncated,
        },
    }
