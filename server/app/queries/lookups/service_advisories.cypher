// Advisories reachable from a service, with minimum depth.
// EXISTS { } is avoided app-wide: on CognoDB it always matches when it
// wraps a variable-length pattern. Here the AFFECTED_BY match is inlined.
// params: serviceId, scopes
MATCH (s:Service {id: $serviceId})
MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version))
WHERE all(r IN relationships(path) WHERE r.scope IN $scopes)
MATCH (v)-[:AFFECTED_BY]->(a:Advisory)
WITH a, min(length(path)) AS depth, collect(DISTINCT v.packageName)[0] AS viaPackage
RETURN a.id AS id, a.summary AS summary, a.severity AS severity,
       a.cvssScore AS cvssScore, a.exploitKnown AS exploitKnown,
       depth, viaPackage
ORDER BY a.cvssScore DESC, depth ASC
