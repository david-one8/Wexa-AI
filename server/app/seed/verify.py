"""Post-load verification.

A loader that reports success without verifying is a loader that silently
ships a broken demo. These assertions run after every load and exit non-zero
on failure.

The fixture checks are the ones that matter most: they are the difference
between "the query runs" and "the query is correct", and they are what makes
a later refactor safe.
"""

from __future__ import annotations

from dataclasses import dataclass

import structlog
from neo4j import Driver

from app.seed import fixtures as F

log = structlog.get_logger()


@dataclass
class Check:
    name: str
    passed: bool
    detail: str


class Verifier:
    def __init__(self, driver: Driver, database: str) -> None:
        self.driver = driver
        self.database = database
        self.checks: list[Check] = []

    def _query(self, cypher: str, params: dict[str, object] | None = None) -> list[dict]:
        records, _, _ = self.driver.execute_query(
            cypher, params or {}, database_=self.database
        )
        return [record.data() for record in records]

    def _add(self, name: str, passed: bool, detail: str) -> None:
        self.checks.append(Check(name, passed, detail))

    # ── structural ──────────────────────────────────────────────────────
    def check_counts(self) -> None:
        rows = self._query(
            """
            CALL { MATCH (n) RETURN count(n) AS nodes }
            CALL { MATCH ()-[r]->() RETURN count(r) AS rels }
            RETURN nodes, rels
            """
        )
        nodes, rels = rows[0]["nodes"], rows[0]["rels"]
        self._add(
            "node/relationship counts",
            nodes > 3000 and rels > 15000,
            f"{nodes:,} nodes, {rels:,} relationships",
        )

        # A label cannot be a query parameter, so each is a pre-written
        # statement rather than an interpolated one — the same containment
        # the app uses for traversal depth. docs/Rules.md 3.1
        label_counts: dict[str, tuple[str, int]] = {
            "Service": ("MATCH (n:Service) RETURN count(n) AS c", 42),
            "Package": ("MATCH (n:Package) RETURN count(n) AS c", 600),
            "Version": ("MATCH (n:Version) RETURN count(n) AS c", 1800),
            "Advisory": ("MATCH (n:Advisory) RETURN count(n) AS c", 120),
            "Maintainer": ("MATCH (n:Maintainer) RETURN count(n) AS c", 250),
            "License": ("MATCH (n:License) RETURN count(n) AS c", 12),
        }
        for label, (statement, minimum) in label_counts.items():
            count = self._query(statement)[0]["c"]
            self._add(f"{label} count", count >= minimum, f"{count} (expected >= {minimum})")

    def check_no_orphans(self) -> None:
        rows = self._query(
            "MATCH (v:Version) WHERE NOT (v)-[:VERSION_OF]->(:Package) RETURN count(v) AS c"
        )
        self._add("no orphan Versions", rows[0]["c"] == 0, f"{rows[0]['c']} orphans")

        rows = self._query(
            "MATCH (s:Service) WHERE NOT (s)-[:DEPENDS_ON]->(:Version) RETURN count(s) AS c"
        )
        self._add("every Service has dependencies", rows[0]["c"] == 0, f"{rows[0]['c']} bare")

    def check_acyclic(self) -> None:
        """The DAG invariant.

        Unbounded variable-length traversal is only safe because the seed
        builds a DAG by construction (layer N may only point to layer < N).
        This proves it held.
        """
        rows = self._query(
            "MATCH (v:Version)-[:REQUIRES*1..8]->(v) RETURN count(*) AS cycles"
        )
        self._add("dependency graph is acyclic", rows[0]["cycles"] == 0, f"{rows[0]['cycles']} cycles")

    # ── fixture narratives ──────────────────────────────────────────────
    def check_headline_blast_radius(self) -> None:
        """CVE-2021-23337 must expose exactly the fixture services, at the
        fixture depths. This is the claim the README and the recording make."""
        rows = self._query(
            """
            MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
            WITH collect(DISTINCT vuln) AS vulnVersions
            MATCH (s:Service)
            MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(target:Version))
            WHERE target IN vulnVersions
              AND all(r IN relationships(path) WHERE r.scope = 'runtime')
            RETURN s.slug AS slug, min(length(path)) AS hops
            ORDER BY hops
            """,
            {"advisoryId": F.HEADLINE_ADVISORY_ID},
        )
        actual = {row["slug"]: row["hops"] for row in rows}
        expected = F.HEADLINE_EXPECTED_SERVICES

        self._add(
            f"{F.HEADLINE_ADVISORY_ID}: exposed service count",
            len(actual) == len(expected),
            f"{len(actual)} exposed, expected {len(expected)}: {sorted(actual)}",
        )
        for slug, depth in expected.items():
            self._add(
                f"{F.HEADLINE_ADVISORY_ID}: {slug} at {depth} hops",
                actual.get(slug) == depth,
                f"actual {actual.get(slug)}",
            )

    def check_deep_traversal(self) -> None:
        rows = self._query(
            """
            MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
            WITH collect(DISTINCT vuln) AS vulnVersions
            MATCH (s:Service)
            MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(target:Version))
            WHERE target IN vulnVersions
              AND all(r IN relationships(path) WHERE r.scope = 'runtime')
            RETURN s.slug AS slug, min(length(path)) AS hops
            """,
            {"advisoryId": F.DEEP_ADVISORY_ID},
        )
        actual = {row["slug"]: row["hops"] for row in rows}
        for slug, depth in F.DEEP_EXPECTED_SERVICES.items():
            self._add(
                f"{F.DEEP_ADVISORY_ID}: {slug} at {depth} hops",
                actual.get(slug) == depth,
                f"actual {actual.get(slug)} (all: {actual})",
            )

    def check_zero_exposure(self) -> None:
        """The negative result must be genuinely negative — this is what
        makes the zero-exposure UI state honest."""
        rows = self._query(
            """
            MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
            WITH collect(DISTINCT vuln.id) AS vulnIds
            MATCH (s:Service)
            OPTIONAL MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)
            WHERE v.id IN vulnIds
            WITH s, count(v) AS hits WHERE hits > 0
            RETURN count(DISTINCT s) AS exposed
            """,
            {"advisoryId": F.ZERO_EXPOSURE_ADVISORY_ID},
        )
        exposed = rows[0]["exposed"]
        # ink-parse is reachable ONLY as a dev dependency of docs-site, so
        # runtime exposure must be zero.
        runtime_rows = self._query(
            """
            MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
            WITH collect(DISTINCT vuln) AS vulnVersions
            MATCH (s:Service)
            MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(t:Version))
            WHERE t IN vulnVersions
              AND all(r IN relationships(path) WHERE r.scope = 'runtime')
            RETURN count(DISTINCT s) AS exposed
            """,
            {"advisoryId": F.ZERO_EXPOSURE_ADVISORY_ID},
        )
        self._add(
            f"{F.ZERO_EXPOSURE_ADVISORY_ID}: zero RUNTIME exposure",
            runtime_rows[0]["exposed"] == 0,
            f"runtime {runtime_rows[0]['exposed']}, any-scope {exposed}",
        )

    def check_estate_wide(self) -> None:
        rows = self._query(
            """
            MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
            WITH collect(DISTINCT vuln) AS vulnVersions
            MATCH (s:Service)
            MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(t:Version))
            WHERE t IN vulnVersions
            RETURN count(DISTINCT s) AS exposed
            """,
            {"advisoryId": F.ESTATE_WIDE_ADVISORY_ID},
        )
        exposed = rows[0]["exposed"]
        self._add(
            f"{F.ESTATE_WIDE_ADVISORY_ID}: estate-wide exposure",
            exposed >= 20,
            f"{exposed} services exposed (expected >= 20)",
        )

    def check_clean_service(self) -> None:
        rows = self._query(
            """
            MATCH (s:Service {slug: $slug})
            OPTIONAL MATCH path = (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)-[:AFFECTED_BY]->(a:Advisory)
            WHERE all(r IN relationships(path) WHERE r.scope = 'runtime')
            RETURN count(DISTINCT a) AS advisories, s.closureSize AS closure
            """,
            {"slug": F.CLEAN_SERVICE_SLUG},
        )
        self._add(
            f"{F.CLEAN_SERVICE_SLUG} is genuinely clean",
            rows[0]["advisories"] == 0,
            f"{rows[0]['advisories']} advisories, closure {rows[0]['closure']}",
        )

    def check_unfixed_advisory(self) -> None:
        rows = self._query(
            """
            MATCH (v:Version)-[r:AFFECTED_BY]->(a:Advisory {id: $advisoryId})
            RETURN count(v) AS affected, collect(DISTINCT r.fixedIn) AS fixedIn
            """,
            {"advisoryId": F.UNFIXED_ADVISORY_ID},
        )
        fixed = [f for f in rows[0]["fixedIn"] if f is not None]
        self._add(
            f"{F.UNFIXED_ADVISORY_ID}: no fix exists",
            rows[0]["affected"] > 0 and not fixed,
            f"{rows[0]['affected']} versions affected, fixedIn={rows[0]['fixedIn']}",
        )

    def check_license_contamination(self) -> None:
        # The claim is that the hero path EXISTS with the right entry point,
        # not that it is the shortest — random packages can also carry
        # copyleft, and a shorter unrelated path is realistic, not a fault.
        rows = self._query(
            """
            MATCH (s:Service {slug: $slug})
            MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(c:Version))
            WHERE c.id = $contaminant
              AND all(r IN relationships(path) WHERE r.scope = 'runtime')
            RETURN [n IN nodes(path) WHERE n:Version | n.id] AS chain,
                   length(path) AS depth
            """,
            {"slug": F.LICENSE_PATH_SERVICE, "contaminant": F.LICENSE_PATH[-1]},
        )
        chain = rows[0]["chain"] if rows else []
        self._add(
            "AGPL contamination path present",
            chain == F.LICENSE_PATH,
            f"{chain}",
        )

        rows = self._query(
            """
            MATCH (v:Version {id: $contaminant})-[:LICENSED_UNDER]->(l:License)
            RETURN l.id AS license, l.category AS category
            """,
            {"contaminant": F.LICENSE_PATH[-1]},
        )
        self._add(
            "contaminant carries strong copyleft",
            bool(rows) and rows[0]["category"] == "strong-copyleft",
            f"{rows[0]['license'] if rows else 'missing'}",
        )

    def check_bus_factor(self) -> None:
        rows = self._query(
            """
            MATCH (m:Maintainer {handle: 'stenographer'})-[:MAINTAINS]->(p:Package)
            MATCH (p)<-[:VERSION_OF]-(v:Version)
            WITH p, collect(v.id) AS versionIds, m
            MATCH (s:Service) WHERE s.tier = 'critical'
            OPTIONAL MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(reached:Version)
            WHERE reached.id IN versionIds
            WITH p, m, s, count(reached) AS hits WHERE hits > 0
            RETURN p.name AS pkg, m.twoFactorEnabled AS twofa,
                   count(DISTINCT s) AS criticalServices
            """
        )
        if not rows:
            self._add("bus-factor fixture reaches critical services", False, "no rows")
            return
        row = rows[0]
        self._add(
            "bus-factor fixture reaches critical services",
            row["criticalServices"] >= 3 and row["twofa"] is False,
            f"{row['pkg']}: {row['criticalServices']} critical services, 2FA={row['twofa']}",
        )

    def check_choke_point(self) -> None:
        rows = self._query(
            """
            MATCH (p:Package {name: 'tessellate'})<-[:VERSION_OF]-(v:Version)
            WITH collect(v.id) AS versionIds
            MATCH (s:Service)
            OPTIONAL MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(t:Version)
            WHERE t.id IN versionIds
            WITH s, count(t) AS hits WHERE hits > 0
            RETURN count(DISTINCT s) AS services
            """
        )
        self._add(
            "choke point spans most of the estate",
            28 <= rows[0]["services"] < 42,
            f"{rows[0]['services']} services (expected 28..41, not all 42)",
        )

    # ── run ─────────────────────────────────────────────────────────────
    def run_all(self) -> bool:
        self.check_counts()
        self.check_no_orphans()
        self.check_acyclic()
        self.check_headline_blast_radius()
        self.check_deep_traversal()
        self.check_zero_exposure()
        self.check_estate_wide()
        self.check_clean_service()
        self.check_unfixed_advisory()
        self.check_license_contamination()
        self.check_bus_factor()
        self.check_choke_point()

        print()
        failed = 0
        for check in self.checks:
            mark = "PASS" if check.passed else "FAIL"
            if not check.passed:
                failed += 1
            print(f"  [{mark}] {check.name:<52} {check.detail}")

        print()
        if failed:
            print(f"  {failed} of {len(self.checks)} checks FAILED")
        else:
            print(f"  All {len(self.checks)} checks passed.")
        return failed == 0
