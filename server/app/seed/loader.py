"""Batched, idempotent graph loader.

Three properties that matter on a 256 MB instance with a ~330 ms network
floor (see docs/TechSpecification.md §10.0):

  * BATCHED — `UNWIND $rows` with 500-row batches, one transaction each.
    A 25,000-statement transaction would exhaust the instance's memory, and
    single-row writes would cost 25,000 x 330 ms of pure network.
  * IDEMPOTENT — MERGE on the unique key for every node and relationship,
    so re-running changes nothing.
  * ORDERED — constraints, then nodes, then relationships. A relationship
    can only be MERGEd once both endpoints exist.
"""

from __future__ import annotations

import time
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import structlog
from neo4j import Driver

from app.seed.generator import Estate

log = structlog.get_logger()

BATCH_SIZE = 500
SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.cypher"

# Generation-only fields that must not reach the database.
STRIP_FIELDS = {"layer"}


def _batches(rows: Sequence[dict[str, Any]], size: int = BATCH_SIZE) -> Iterator[list[dict[str, Any]]]:
    for start in range(0, len(rows), size):
        yield [
            {k: v for k, v in row.items() if k not in STRIP_FIELDS}
            for row in rows[start : start + size]
        ]


class GraphLoader:
    def __init__(self, driver: Driver, database: str) -> None:
        self.driver = driver
        self.database = database
        self.written = 0

    def _write(self, cypher: str, params: dict[str, Any] | None = None) -> Any:
        """Run a write statement and DISCARD its records.

        Deliberately `session.run(...).consume()` rather than
        `driver.execute_query(...)`: CognoDB returns a record for a MERGE
        that declares no RETURN clause, and execute_query's eager result
        mapper rejects that as a keys/values length mismatch. `.consume()`
        never materialises records, so the mismatch cannot arise — and we
        get the write counters for free.
        """
        with self.driver.session(database=self.database) as session:
            return session.run(cypher, params or {}).consume()

    # ── schema ──────────────────────────────────────────────────────────
    def apply_schema(self) -> None:
        statements = [
            line.strip()
            for line in SCHEMA_PATH.read_text(encoding="utf-8").split(";")
            if line.strip() and not _is_comment_only(line)
        ]

        applied = 0
        for statement in statements:
            try:
                self._write(statement)
                applied += 1
            except Exception as exc:  # noqa: BLE001
                # A schema step that hard-fails on a managed tier is not
                # worth the coupling — warn and continue. docs/Rules.md §3.6
                log.warning(
                    "schema.statement_failed",
                    error=str(exc)[:160],
                    statement=statement.splitlines()[0][:80],
                )
        log.info("schema.applied", statements=applied, total=len(statements))

    # ── generic writer ──────────────────────────────────────────────────
    def _run_batches(self, label: str, cypher: str, rows: Sequence[dict[str, Any]]) -> None:
        if not rows:
            log.info("load.skipped", entity=label, rows=0)
            return

        started = time.perf_counter()
        for batch in _batches(rows):
            self._write(cypher, {"rows": batch})
            self.written += len(batch)

        elapsed = time.perf_counter() - started
        log.info(
            "load.written",
            entity=label,
            rows=len(rows),
            seconds=round(elapsed, 1),
            rows_per_second=int(len(rows) / elapsed) if elapsed > 0 else 0,
        )

    # ── nodes ───────────────────────────────────────────────────────────
    def load_nodes(self, estate: Estate) -> None:
        self._write(
            """
            MERGE (o:Organization {id: $id})
            SET o.name = $name, o.slug = $slug, o.createdAt = datetime($createdAt)
            """,
            estate.organization,
        )

        self._run_batches(
            "Team",
            """
            UNWIND $rows AS row
            MERGE (t:Team {id: row.id})
            SET t.name = row.name,
                t.slackChannel = row.slackChannel,
                t.headcount = row.headcount
            """,
            estate.teams,
        )

        self._run_batches(
            "License",
            """
            UNWIND $rows AS row
            MERGE (l:License {id: row.id})
            SET l.name = row.name, l.category = row.category,
                l.osiApproved = row.osiApproved, l.url = row.url
            """,
            estate.licenses,
        )

        self._run_batches(
            "Weakness",
            """
            UNWIND $rows AS row
            MERGE (w:Weakness {id: row.id})
            SET w.name = row.name
            """,
            estate.weaknesses,
        )

        self._run_batches(
            "Maintainer",
            """
            UNWIND $rows AS row
            MERGE (m:Maintainer {id: row.id})
            SET m.handle = row.handle,
                m.displayName = row.displayName,
                m.twoFactorEnabled = row.twoFactorEnabled,
                m.accountCreatedAt = date(row.accountCreatedAt)
            """,
            estate.maintainers,
        )

        self._run_batches(
            "Package",
            """
            UNWIND $rows AS row
            MERGE (p:Package {id: row.id})
            SET p.name = row.name, p.ecosystem = row.ecosystem,
                p.description = row.description, p.repoUrl = row.repoUrl,
                p.weeklyDownloads = row.weeklyDownloads,
                p.firstPublishedAt = date(row.firstPublishedAt),
                p.isDeprecated = row.isDeprecated
            """,
            estate.packages,
        )

        self._run_batches(
            "Version",
            """
            UNWIND $rows AS row
            MERGE (v:Version {id: row.id})
            SET v.version = row.version, v.packageName = row.packageName,
                v.ecosystem = row.ecosystem,
                v.major = row.major, v.minor = row.minor, v.patch = row.patch,
                v.publishedAt = datetime(row.publishedAt),
                v.isDeprecated = row.isDeprecated,
                v.hasInstallScript = row.hasInstallScript,
                v.unpackedSizeKb = row.unpackedSizeKb,
                v.isPrerelease = row.isPrerelease
            """,
            estate.versions,
        )

        self._run_batches(
            "Service",
            """
            UNWIND $rows AS row
            MERGE (s:Service {id: row.id})
            SET s.name = row.name, s.slug = row.slug,
                s.description = row.description, s.tier = row.tier,
                s.environment = row.environment,
                s.internetFacing = row.internetFacing,
                s.language = row.language, s.repoUrl = row.repoUrl,
                s.lastDeployedAt = datetime(row.lastDeployedAt),
                s.directDependencyCount = row.directDependencyCount,
                s.closureSize = row.closureSize,
                s.maxDepth = row.maxDepth
            """,
            estate.services,
        )

        self._run_batches(
            "Advisory",
            """
            UNWIND $rows AS row
            MERGE (a:Advisory {id: row.id})
            SET a.summary = row.summary, a.details = row.details,
                a.severity = row.severity, a.cvssScore = row.cvssScore,
                a.cvssVector = row.cvssVector,
                a.publishedAt = datetime(row.publishedAt),
                a.exploitKnown = row.exploitKnown,
                a.referenceUrl = row.referenceUrl
            """,
            estate.advisories,
        )

    # ── relationships ───────────────────────────────────────────────────
    def load_relationships(self, estate: Estate) -> None:
        self._run_batches(
            "OWNS",
            """
            UNWIND $rows AS row
            MATCH (o:Organization {id: row.orgId}), (s:Service {id: row.serviceId})
            MERGE (o)-[:OWNS]->(s)
            """,
            estate.owns,
        )

        self._run_batches(
            "RESPONSIBLE_FOR",
            """
            UNWIND $rows AS row
            MATCH (t:Team {id: row.teamId}), (s:Service {id: row.serviceId})
            MERGE (t)-[r:RESPONSIBLE_FOR]->(s)
            SET r.since = date(row.since)
            """,
            estate.responsible_for,
        )

        self._run_batches(
            "VERSION_OF",
            """
            UNWIND $rows AS row
            MATCH (v:Version {id: row.versionId}), (p:Package {id: row.packageId})
            MERGE (v)-[:VERSION_OF]->(p)
            """,
            estate.version_of,
        )

        self._run_batches(
            "LATEST_VERSION",
            """
            UNWIND $rows AS row
            MATCH (p:Package {id: row.packageId}), (v:Version {id: row.versionId})
            MERGE (p)-[:LATEST_VERSION]->(v)
            """,
            estate.latest_version,
        )

        self._run_batches(
            "SUPERSEDED_BY",
            """
            UNWIND $rows AS row
            MATCH (a:Version {id: row.fromId}), (b:Version {id: row.toId})
            MERGE (a)-[r:SUPERSEDED_BY]->(b)
            SET r.isBreaking = row.isBreaking
            """,
            estate.superseded_by,
        )

        self._run_batches(
            "LICENSED_UNDER",
            """
            UNWIND $rows AS row
            MATCH (v:Version {id: row.versionId}), (l:License {id: row.licenseId})
            MERGE (v)-[:LICENSED_UNDER]->(l)
            """,
            estate.licensed_under,
        )

        self._run_batches(
            "PUBLISHED_BY",
            """
            UNWIND $rows AS row
            MATCH (v:Version {id: row.versionId}), (m:Maintainer {id: row.maintainerId})
            MERGE (v)-[:PUBLISHED_BY]->(m)
            """,
            estate.published_by,
        )

        self._run_batches(
            "MAINTAINS",
            """
            UNWIND $rows AS row
            MATCH (m:Maintainer {id: row.maintainerId}), (p:Package {id: row.packageId})
            MERGE (m)-[r:MAINTAINS]->(p)
            SET r.role = row.role, r.since = date(row.since)
            """,
            estate.maintains,
        )

        self._run_batches(
            "DEPENDS_ON",
            """
            UNWIND $rows AS row
            MATCH (s:Service {id: row.serviceId}), (v:Version {id: row.versionId})
            MERGE (s)-[r:DEPENDS_ON]->(v)
            SET r.scope = row.scope,
                r.declaredRange = row.declaredRange,
                r.addedAt = date(row.addedAt)
            """,
            estate.depends_on,
        )

        self._run_batches(
            "REQUIRES",
            """
            UNWIND $rows AS row
            MATCH (a:Version {id: row.fromId}), (b:Version {id: row.toId})
            MERGE (a)-[r:REQUIRES]->(b)
            SET r.scope = row.scope,
                r.declaredRange = row.declaredRange,
                r.optional = row.optional
            """,
            estate.requires,
        )

        self._run_batches(
            "AFFECTED_BY",
            """
            UNWIND $rows AS row
            MATCH (v:Version {id: row.versionId}), (a:Advisory {id: row.advisoryId})
            MERGE (v)-[r:AFFECTED_BY]->(a)
            SET r.introducedIn = row.introducedIn,
                r.fixedIn = row.fixedIn,
                r.isWithdrawn = row.isWithdrawn
            """,
            estate.affected_by,
        )

        self._run_batches(
            "CLASSIFIED_AS",
            """
            UNWIND $rows AS row
            MATCH (a:Advisory {id: row.advisoryId}), (w:Weakness {id: row.weaknessId})
            MERGE (a)-[:CLASSIFIED_AS]->(w)
            """,
            estate.classified_as,
        )

    # ── reset ───────────────────────────────────────────────────────────
    def reset(self) -> int:
        """Delete everything, in batches.

        Batched because a single DETACH DELETE over 22,000 relationships
        would build a transaction far larger than 256 MB allows.
        """
        deleted = 0
        while True:
            # Read the count from the write counters rather than a RETURN
            # clause — same reason as _write().
            summary = self._write("MATCH (n) WITH n LIMIT 5000 DETACH DELETE n")
            removed = summary.counters.nodes_deleted
            deleted += removed
            if removed == 0:
                break
            log.info("reset.batch", removed=removed, total=deleted)
        return deleted


def _is_comment_only(chunk: str) -> bool:
    lines = [line.strip() for line in chunk.strip().splitlines()]
    return all(not line or line.startswith("//") for line in lines)
