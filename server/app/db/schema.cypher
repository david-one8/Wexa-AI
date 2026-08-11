// ═══════════════════════════════════════════════════════════════════════
//  Understory — constraints and indexes
//
//  Run before any data load. Idempotent: every statement uses
//  IF NOT EXISTS and is safe to re-run.
//
//  The loader splits this file on the statement terminator, because Bolt
//  executes one statement per call. Do not use that character inside a
//  comment here — it would split the file mid-comment.
//
//  Every index here backs a specific query in docs/Schema.md §8. An index
//  with no named query is an index that costs writes and buys nothing.
// ═══════════════════════════════════════════════════════════════════════

// ─── Uniqueness ────────────────────────────────────────────────────────
// Each of these also creates the backing index used as the ANCHOR for the
// traversals in §8. On a burstable 0.5 vCPU instance the difference between
// an anchored traversal and a label scan is roughly two orders of
// magnitude — this is the most important performance property in the whole
// design. See docs/Schema.md §5.
CREATE CONSTRAINT org_id IF NOT EXISTS FOR (n:Organization) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT team_id IF NOT EXISTS FOR (n:Team) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT service_id IF NOT EXISTS FOR (n:Service) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT service_slug IF NOT EXISTS FOR (n:Service) REQUIRE n.slug IS UNIQUE;
CREATE CONSTRAINT package_id IF NOT EXISTS FOR (n:Package) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT version_id IF NOT EXISTS FOR (n:Version) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT advisory_id IF NOT EXISTS FOR (n:Advisory) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT maintainer_id IF NOT EXISTS FOR (n:Maintainer) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT license_id IF NOT EXISTS FOR (n:License) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT weakness_id IF NOT EXISTS FOR (n:Weakness) REQUIRE n.id IS UNIQUE;

// ─── Secondary indexes ─────────────────────────────────────────────────
CREATE INDEX version_pkgname IF NOT EXISTS FOR (n:Version) ON (n.packageName);
CREATE INDEX package_name IF NOT EXISTS FOR (n:Package) ON (n.name);
CREATE INDEX advisory_severity IF NOT EXISTS FOR (n:Advisory) ON (n.severity);
CREATE INDEX advisory_published IF NOT EXISTS FOR (n:Advisory) ON (n.publishedAt);
CREATE INDEX service_tier IF NOT EXISTS FOR (n:Service) ON (n.tier);
CREATE INDEX license_category IF NOT EXISTS FOR (n:License) ON (n.category);
CREATE INDEX maintainer_2fa IF NOT EXISTS FOR (n:Maintainer) ON (n.twoFactorEnabled);

// ─── Full-text: powers the unified search palette ──────────────────────
// Probed as available on the c0 tier. The loader still treats a failure
// here as a warning rather than an abort — a schema step that hard-fails
// on a managed tier is not worth the coupling. docs/Rules.md §3.6
CREATE FULLTEXT INDEX entity_search IF NOT EXISTS
FOR (n:Package|Service|Advisory|Maintainer)
ON EACH [n.name, n.summary, n.handle, n.description];
