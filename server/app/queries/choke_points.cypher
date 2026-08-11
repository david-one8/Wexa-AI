// Q6 — packages lying on the most distinct service->advisory routes.
// A path-restricted betweenness PROXY over shortest paths, not true
// betweenness centrality. Plain openCypher: no GDS dependency.
// params: severities: list[str], limit: int
MATCH (adv:Advisory)<-[:AFFECTED_BY]-(vuln:Version)
WHERE adv.severity IN $severities
WITH collect(DISTINCT vuln) AS vulnVersions

MATCH (s:Service)
MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version))
WHERE v IN vulnVersions
  AND all(r IN relationships(path) WHERE r.scope = 'runtime')

UNWIND [n IN nodes(path) WHERE n:Version] AS hop
WITH hop, s, v
WHERE hop <> v
MATCH (hop)-[:VERSION_OF]->(p:Package)

WITH p,
     count(DISTINCT s) AS servicesOnPath,
     count(DISTINCT v) AS advisoriesRoutedThrough
RETURN p.name AS packageName,
       p.id   AS packageId,
       servicesOnPath,
       advisoriesRoutedThrough,
       servicesOnPath * advisoriesRoutedThrough AS chokeScore
ORDER BY chokeScore DESC, packageName
LIMIT $limit
