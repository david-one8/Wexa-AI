"""Report the ACTUAL blast radius of each fixture advisory.

Chains that share intermediate packages create additional reachability that
hand-authored expectations miss. Rather than guess, measure — then assert the
measured truth. Paths to the fixture packages come only from the hand-wired
chains (those packages are excluded from random edge selection), so these
numbers are deterministic across seed runs.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from neo4j import GraphDatabase  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.seed import fixtures as F  # noqa: E402

BLAST = """
MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
WITH collect(DISTINCT vuln) AS vulnVersions
MATCH (s:Service)
MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(target:Version))
WHERE target IN vulnVersions
  AND all(r IN relationships(path) WHERE r.scope IN $scopes)
RETURN s.slug AS slug, s.tier AS tier, min(length(path)) AS hops
ORDER BY hops, slug
"""

settings = get_settings()
driver = GraphDatabase.driver(
    settings.cognodb_uri,
    auth=(settings.cognodb_user, settings.cognodb_password.get_secret_value()),
)

for advisory in F.ADVISORY_FIXTURES:
    for scopes, label in ((["runtime"], "runtime"), (["runtime", "dev"], "runtime+dev")):
        records, _, _ = driver.execute_query(
            BLAST,
            {"advisoryId": advisory["id"], "scopes": scopes},
            database_=settings.cognodb_database,
        )
        rows = [r.data() for r in records]
        print(f"\n{advisory['id']}  ({advisory['package']})  [{label}]")
        print(f"  {len(rows)} exposed")
        for row in rows:
            print(f"    {row['slug']:<22} {row['hops']} hops   {row['tier']}")

driver.close()
