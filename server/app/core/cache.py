"""In-process TTL cache for estate-wide queries.

One process, static seeded data, a two-minute window: a dict is the correct
answer here and a cache server would be architecture theatre.

Applied only to estate-wide aggregates — the expensive, near-static ones.
Detail endpoints stay uncached, because a stale service profile is more
confusing than a slow one.
"""

from __future__ import annotations

import json
from typing import Any

from cachetools import TTLCache

# Query names eligible for caching. An allow-list rather than a flag on the
# call site, so it is auditable in one place.
CACHEABLE: frozenset[str] = frozenset(
    {
        "estate_leaderboard",
        "maintainer_bus_factor",
        "license_contamination",
        "choke_points",
        "lookups/estate_stats",
    }
)


class QueryCache:
    def __init__(self, ttl_seconds: int, maxsize: int = 256) -> None:
        self._cache: TTLCache[str, tuple[list[dict[str, Any]], float]] = TTLCache(
            maxsize=maxsize, ttl=ttl_seconds
        )

    @staticmethod
    def _key(query_name: str, params: dict[str, Any]) -> str:
        return f"{query_name}|{json.dumps(params, sort_keys=True, default=str)}"

    def get(
        self, query_name: str, params: dict[str, Any]
    ) -> tuple[list[dict[str, Any]], float] | None:
        if query_name not in CACHEABLE:
            return None
        return self._cache.get(self._key(query_name, params))

    def put(
        self,
        query_name: str,
        params: dict[str, Any],
        records: list[dict[str, Any]],
        elapsed_ms: float,
    ) -> None:
        if query_name not in CACHEABLE:
            return
        self._cache[self._key(query_name, params)] = (records, elapsed_ms)

    def clear(self) -> None:
        self._cache.clear()
