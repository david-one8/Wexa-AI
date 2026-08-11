// Q1b — services with no path to $advisoryId under $scopes.
// Scope-aware so exposed + unexposed always totals the estate.
//
// NOTE: EXISTS { } wrapping a variable-length pattern ALWAYS matches on
// CognoDB — measured against a package with provably zero paths. Semi- and
// anti-joins across the estate use OPTIONAL MATCH + count throughout.
// params: advisoryId: str, scopes: list[str]
MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
WITH collect(DISTINCT vuln.id) AS vulnIds
MATCH (s:Service)
OPTIONAL MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version))
WHERE v.id IN vulnIds
  AND all(r IN relationships(path) WHERE r.scope IN $scopes)
WITH s, count(path) AS hits
WHERE hits = 0
RETURN s.id AS serviceId, s.name AS serviceName, s.slug AS slug, s.tier AS tier
ORDER BY s.name
