from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from app.core.errors import QueryNotRegisteredError

QUERY_DIR = Path(__file__).parent


@lru_cache(maxsize=None)
def load_query(name: str) -> str:
    path = (QUERY_DIR / f"{name}.cypher").resolve()
    # The registry is an allow-list, but resolve-and-check anyway so a name
    # can never escape the query directory.
    if not path.is_file() or QUERY_DIR.resolve() not in path.parents:
        raise QueryNotRegisteredError(name)
    return path.read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def registry() -> dict[str, str]:
    names = {}
    for path in sorted(QUERY_DIR.rglob("*.cypher")):
        name = path.relative_to(QUERY_DIR).with_suffix("").as_posix()
        names[name] = load_query(name)
    return names


def warm_cache() -> int:
    """Load every query at startup so a missing or renamed file fails on
    boot rather than on the first request that happens to need it."""
    return len(registry())
