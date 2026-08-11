"""Verify the driver APIs the repository layer depends on, and measure RTT.

The connection check proved we can reach the instance. This proves the
specific calls in docs/TechSpecification.md §5.3 work on the installed driver
version, and establishes the network floor every query time sits on top of.
"""

from __future__ import annotations

import statistics
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import neo4j  # noqa: E402
from neo4j import GraphDatabase  # noqa: E402

from app.config import get_settings  # noqa: E402

settings = get_settings()
driver = GraphDatabase.driver(
    settings.cognodb_uri,
    auth=(settings.cognodb_user, settings.cognodb_password.get_secret_value()),
    max_connection_pool_size=settings.max_connection_pool_size,
)

print(f"driver version: {neo4j.__version__}\n")

# ── 1. Baseline round-trip latency ───────────────────────────────────────
samples: list[float] = []
with driver.session(database=settings.cognodb_database) as session:
    for _ in range(12):
        started = perf_counter()
        session.run("RETURN 1 AS ok").single()
        samples.append((perf_counter() - started) * 1000)

samples.sort()
print("RETURN 1 round trip over a warm connection:")
print(f"  min    {samples[0]:.1f} ms")
print(f"  median {statistics.median(samples):.1f} ms")
print(f"  p95    {samples[int(len(samples) * 0.95) - 1]:.1f} ms")
print(f"  max    {samples[-1]:.1f} ms")
print("  → this is the network floor under every query.\n")

# ── 2. Read-only session mode ────────────────────────────────────────────
# All application sessions are read-only so a write cannot execute through
# the request path at all. See docs/Rules.md §3.3.
print("read-only session:")
try:
    with driver.session(
        database=settings.cognodb_database,
        default_access_mode=neo4j.READ_ACCESS,
    ) as session:
        session.run("RETURN 1").single()
    print("  ✓ default_access_mode=READ_ACCESS accepted")
except Exception as exc:
    print(f"  ✗ {type(exc).__name__}: {exc}")

# ── 3. Per-query timeout ─────────────────────────────────────────────────
print("\nquery timeout:")
try:
    with driver.session(database=settings.cognodb_database) as session:
        session.run("RETURN 1", timeout=5).single()
    print("  ✓ session.run(..., timeout=) accepted")
except Exception as exc:
    print(f"  ✗ {type(exc).__name__}: {exc}")

# ── 4. Parameterised execution — the rule the whole codebase turns on ────
print("\nparameterised execution:")
try:
    with driver.session(database=settings.cognodb_database) as session:
        rec = session.run(
            "RETURN $advisoryId AS id, $scopes AS scopes",
            {"advisoryId": "CVE-2021-23337", "scopes": ["runtime"]},
        ).single()
    print(f"  ✓ params bound: {rec['id']} {rec['scopes']}")
except Exception as exc:
    print(f"  ✗ {type(exc).__name__}: {exc}")

# ── 5. Constraint + index DDL (needed by schema.cypher in Phase 2) ───────
print("\nschema DDL support:")
for stmt, label in [
    (
        "CREATE CONSTRAINT probe_unique IF NOT EXISTS "
        "FOR (n:__Probe) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT ... IF NOT EXISTS",
    ),
    (
        "CREATE INDEX probe_index IF NOT EXISTS FOR (n:__Probe) ON (n.name)",
        "CREATE INDEX ... IF NOT EXISTS",
    ),
    (
        "CREATE FULLTEXT INDEX probe_ft IF NOT EXISTS "
        "FOR (n:__Probe) ON EACH [n.name]",
        "CREATE FULLTEXT INDEX",
    ),
]:
    try:
        driver.execute_query(stmt, database_=settings.cognodb_database)
        print(f"  ✓ {label}")
    except Exception as exc:
        print(f"  ✗ {label} — {type(exc).__name__}: {str(exc)[:110]}")

# ── 6. Variable-length + shortestPath planning (the core of every query) ─
print("\ntraversal syntax:")
for stmt, label in [
    ("EXPLAIN MATCH (a)-[:R*1..8]->(b) RETURN b", "variable-length *1..8"),
    (
        "EXPLAIN MATCH p = shortestPath((a:__Probe)-[:R*1..8]->(b:__Probe)) RETURN p",
        "shortestPath",
    ),
    (
        "EXPLAIN MATCH p = allShortestPaths((a:__Probe)-[:R*1..6]-(b:__Probe)) RETURN p",
        "allShortestPaths",
    ),
    (
        "EXPLAIN MATCH p = (a:__Probe)-[:R*1..4]->(b) "
        "WHERE all(r IN relationships(p) WHERE r.scope = 'runtime') RETURN p",
        "all(r IN relationships(p) ...)  ← the SQL-awkward predicate",
    ),
    (
        "EXPLAIN MATCH (s:__Probe) WHERE EXISTS { MATCH (s)-[:R*1..8]->(:__Probe) } RETURN s",
        "EXISTS { ... } subquery",
    ),
    (
        "EXPLAIN MATCH (s:__Probe) CALL { WITH s MATCH (s)-[:R]->(v) RETURN count(v) AS c } RETURN c",
        "CALL { } subquery",
    ),
]:
    try:
        driver.execute_query(stmt, database_=settings.cognodb_database)
        print(f"  ✓ {label}")
    except Exception as exc:
        print(f"  ✗ {label} — {type(exc).__name__}: {str(exc)[:110]}")

# ── cleanup ──────────────────────────────────────────────────────────────
for stmt in (
    "DROP CONSTRAINT probe_unique IF EXISTS",
    "DROP INDEX probe_index IF EXISTS",
    "DROP INDEX probe_ft IF EXISTS",
):
    try:
        driver.execute_query(stmt, database_=settings.cognodb_database)
    except Exception:  # noqa: BLE001, S110
        pass

driver.close()
print("\nprobe complete.")
