from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time
from time import perf_counter
from typing import Any

import structlog
from neo4j import READ_ACCESS, Driver
from neo4j.exceptions import Neo4jError

from app.config import Settings
from app.core.cache import QueryCache
from app.core.errors import QueryFailedError, QueryTimeoutError
from app.db.driver import translate_driver_error
from app.queries import load_query

log = structlog.get_logger()


def _jsonable(value: Any) -> Any:
    """Neo4j temporal types don't serialise to JSON, and CognoDB's toString()
    on a date does not produce ISO text. Normalise once, at the boundary,
    so no route handler has to think about it."""
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    if isinstance(value, datetime | date | time):
        return value.isoformat()
    if hasattr(value, "iso_format"):
        return value.iso_format()
    if type(value).__name__ in {"Date", "DateTime", "Time", "Duration"}:
        return str(value)
    return value


@dataclass
class QueryResult:
    records: list[dict[str, Any]]
    query_name: str
    elapsed_ms: float
    params: dict[str, Any] = field(default_factory=dict)
    cached: bool = False

    @property
    def first(self) -> dict[str, Any] | None:
        return self.records[0] if self.records else None


_cache: QueryCache | None = None


def get_cache(settings: Settings) -> QueryCache:
    global _cache
    if _cache is None:
        _cache = QueryCache(settings.cache_ttl_seconds)
    return _cache


class BaseRepository:
    def __init__(self, driver: Driver, settings: Settings) -> None:
        self._driver = driver
        self._settings = settings
        self._cache = get_cache(settings)

    def run_read(
        self,
        query_name: str,
        params: dict[str, Any] | None = None,
        *,
        cypher: str | None = None,
    ) -> QueryResult:
        statement = cypher if cypher is not None else load_query(query_name)
        bound = params or {}

        hit = self._cache.get(query_name, bound)
        if hit is not None:
            records, original_ms = hit
            log.info("cypher.cached", query=query_name, rows=len(records))
            return QueryResult(records, query_name, original_ms, bound, cached=True)

        started = perf_counter()

        try:
            with self._driver.session(
                database=self._settings.cognodb_database,
                default_access_mode=READ_ACCESS,
            ) as session:
                result = session.run(
                    statement, bound, timeout=self._settings.query_timeout_seconds
                )
                records = [_jsonable(record.data()) for record in result]
        except Neo4jError as exc:
            translated = translate_driver_error(exc, self._settings)
            if translated is not exc:
                raise translated from exc
            code = getattr(exc, "code", "") or ""
            if "Timeout" in code or "TransactionTimedOut" in code:
                raise QueryTimeoutError(
                    "This traversal took too long.",
                    detail=f"{query_name} exceeded {self._settings.query_timeout_seconds}s.",
                ) from exc
            raise QueryFailedError(
                "The database could not complete this query.",
                detail=f"{query_name}: {code}",
            ) from exc
        except Exception as exc:
            translated = translate_driver_error(exc, self._settings)
            if translated is not exc:
                raise translated from exc
            raise

        elapsed_ms = round((perf_counter() - started) * 1000, 1)
        log.info("cypher.executed", query=query_name, rows=len(records), ms=elapsed_ms)
        self._cache.put(query_name, bound, records, elapsed_ms)
        return QueryResult(records, query_name, elapsed_ms, bound)
