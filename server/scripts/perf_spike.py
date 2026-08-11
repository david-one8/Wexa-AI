"""Phase 2 perf spike: does depth-8 traversal survive a 0.5 vCPU instance?

Measures each production query against the seeded graph and checks that its
plan is anchored on an index seek rather than a label scan.
"""

from __future__ import annotations

import statistics
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from neo4j import GraphDatabase  # noqa: E402

from app.config import get_settings  # noqa: E402

RUNS = 5

QUERIES: list[tuple[str, str, dict]] = [
    ("health", "RETURN 1 AS ok", {}),
    (
        "Q1 blast radius (depth 8)",
        """
        MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
        WITH collect(DISTINCT vuln) AS vulnVersions
        MATCH (s:Service)
        MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(target:Version))
        WHERE target IN vulnVersions
          AND all(r IN relationships(path) WHERE r.scope IN $scopes)
        WITH s, path, min(length(path)) AS hops
        RETURN s.id, s.name, s.tier, hops,
               [n IN nodes(path) WHERE n:Version | n.id] AS chain
        ORDER BY hops
        """,
        {"advisoryId": "CVE-2021-23337", "scopes": ["runtime"]},
    ),
    (
        "Q1 blast radius (estate-wide, 22)",
        """
        MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
        WITH collect(DISTINCT vuln) AS vulnVersions
        MATCH (s:Service)
        MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(target:Version))
        WHERE target IN vulnVersions
          AND all(r IN relationships(path) WHERE r.scope IN $scopes)
        RETURN s.id, min(length(path)) AS hops
        """,
        {"advisoryId": "GHSA-cb4t-9r7m-xk2d", "scopes": ["runtime"]},
    ),
    (
        "Q1b unexposed services",
        """
        MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
        WITH collect(DISTINCT vuln) AS vulnVersions
        MATCH (s:Service)
        WHERE NOT EXISTS {
          MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version) WHERE v IN vulnVersions
        }
        RETURN count(s) AS safe
        """,
        {"advisoryId": "CVE-2021-23337"},
    ),
    (
        "Q3 bus factor",
        """
        MATCH (m:Maintainer)-[:MAINTAINS]->(p:Package)
        WHERE m.twoFactorEnabled = false
        WITH p, collect(m) AS maintainers
        WHERE size(maintainers) = 1
        WITH p, head(maintainers) AS sole
        MATCH (p)<-[:VERSION_OF]-(v:Version)
        WITH p, sole, collect(v) AS versions
        MATCH (s:Service) WHERE s.tier IN $tiers AND EXISTS {
          MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v2:Version) WHERE v2 IN versions
        }
        RETURN p.name, sole.handle, count(DISTINCT s) AS services
        ORDER BY services DESC LIMIT 20
        """,
        {"tiers": ["critical", "high"]},
    ),
    (
        "Q4 licence contamination",
        """
        MATCH (lic:License) WHERE lic.category IN $categories
        MATCH (v:Version)-[:LICENSED_UNDER]->(lic)
        WITH collect(DISTINCT v) AS licensed
        MATCH (s:Service)
        WHERE EXISTS {
          MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(c:Version) WHERE c IN licensed
        }
        WITH s, licensed
        MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(c:Version))
        WHERE c IN licensed AND all(r IN relationships(path) WHERE r.scope = 'runtime')
        MATCH (c)-[:LICENSED_UNDER]->(lic:License)
        WITH s, lic, path ORDER BY length(path)
        WITH s, lic, collect(path)[0] AS best
        RETURN s.name, lic.id, length(best) AS depth,
               [n IN nodes(best) WHERE n:Version | n.id] AS chain
        ORDER BY depth
        """,
        {"categories": ["strong-copyleft"]},
    ),
    (
        "Q6 choke points",
        """
        MATCH (adv:Advisory)<-[:AFFECTED_BY]-(vuln:Version)
        WHERE adv.severity IN $severities
        WITH collect(DISTINCT vuln) AS vulnVersions
        MATCH (s:Service)
        MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version))
        WHERE v IN vulnVersions AND all(r IN relationships(path) WHERE r.scope = 'runtime')
        UNWIND [n IN nodes(path) WHERE n:Version] AS hop
        WITH hop, s, v WHERE hop <> v
        MATCH (hop)-[:VERSION_OF]->(p:Package)
        RETURN p.name, count(DISTINCT s) AS services, count(DISTINCT v) AS advisories
        ORDER BY services * advisories DESC LIMIT 10
        """,
        {"severities": ["critical", "high"]},
    ),
    (
        "Q8 service profile",
        """
        MATCH (s:Service {slug: $slug})
        CALL { WITH s MATCH (s)-[d:DEPENDS_ON]->(v:Version) RETURN count(d) AS directCount }
        CALL { WITH s MATCH p = (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)
               WHERE all(r IN relationships(p) WHERE r.scope IN $scopes)
               RETURN count(DISTINCT v) AS closureSize, max(length(p)) AS maxDepth }
        CALL { WITH s MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)-[:AFFECTED_BY]->(a:Advisory)
               RETURN count(DISTINCT a) AS advisoryCount }
        RETURN s.name, directCount, closureSize, maxDepth, advisoryCount
        """,
        {"slug": "billing-api", "scopes": ["runtime"]},
    ),
    (
        "Q10 estate leaderboard",
        """
        MATCH (s:Service)
        OPTIONAL MATCH p = (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)-[:AFFECTED_BY]->(a:Advisory)
        WHERE all(r IN relationships(p) WHERE r.scope = 'runtime')
        WITH s, a, min(length(p)) AS depth
        WITH s, count(a) AS advisoryCount,
             sum(CASE a.severity WHEN 'critical' THEN 10.0 WHEN 'high' THEN 5.0
                                 WHEN 'moderate' THEN 2.0 ELSE 0.5 END
                 / CASE WHEN depth IS NULL THEN 1.0 ELSE toFloat(depth) END) AS raw
        RETURN s.name, advisoryCount, round(raw * 10) / 10 AS score
        ORDER BY score DESC LIMIT 10
        """,
        {},
    ),
]

settings = get_settings()
driver = GraphDatabase.driver(
    settings.cognodb_uri,
    auth=(settings.cognodb_user, settings.cognodb_password.get_secret_value()),
    max_connection_pool_size=settings.max_connection_pool_size,
)

# Warm the pool: the first statement on a fresh connection pays TLS setup,
# which otherwise lands in the first query's sample and dominates its p95.
with driver.session(database=settings.cognodb_database) as warmup:
    for _ in range(3):
        warmup.run("RETURN 1").consume()

print(f"\n  {RUNS} runs each, warm pool. Network floor ~330 ms.\n")
print(f"  {'query':<34} {'p50':>8} {'p95':>8} {'rows':>6}   anchored")
print(f"  {'-' * 34} {'-' * 8} {'-' * 8} {'-' * 6}   {'-' * 8}")

failures = 0
for name, cypher, params in QUERIES:
    samples: list[float] = []
    rows = 0
    with driver.session(database=settings.cognodb_database) as session:
        for _ in range(RUNS):
            started = perf_counter()
            result = list(session.run(cypher, params))
            samples.append((perf_counter() - started) * 1000)
            rows = len(result)

        anchored = "n/a"
        if params:
            try:
                plan_result = session.run(f"EXPLAIN {cypher}", params)
                plan = plan_result.consume().plan
                text = str(plan)
                seeks = text.count("NodeIndexSeek") + text.count("NodeUniqueIndexSeek")
                scans = text.count("NodeByLabelScan") + text.count("AllNodesScan")
                anchored = "seek" if seeks else (f"SCAN x{scans}" if scans else "?")
            except Exception:
                anchored = "?"

    samples.sort()
    p50 = statistics.median(samples)
    p95 = samples[min(len(samples) - 1, int(len(samples) * 0.95))]
    budget = {"health": 400, "Q1 blast radius (depth 8)": 900}.get(name, 1200)
    flag = "" if p95 <= budget else "  OVER BUDGET"
    if p95 > budget:
        failures += 1
    print(f"  {name:<34} {p50:>7.0f}ms {p95:>7.0f}ms {rows:>6}   {anchored}{flag}")

print()
print(f"  {'PASS — all within budget' if failures == 0 else f'{failures} query(s) over budget'}\n")
driver.close()
sys.exit(1 if failures else 0)
