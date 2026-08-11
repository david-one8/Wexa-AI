// Q5 — packages sharing service closures with $packageId.
// params: packageId: str, minShared: int, limit: int
MATCH (target:Package {id: $packageId})<-[:VERSION_OF]-(tv:Version)
WITH target, collect(tv.id) AS targetIds
MATCH (s:Service)
OPTIONAL MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)
WHERE v.id IN targetIds
WITH target, s, count(v) AS hits
WHERE hits > 0
WITH target, collect(DISTINCT s) AS hosts
WHERE size(hosts) > 0

UNWIND hosts AS host
MATCH (host)-[:DEPENDS_ON|REQUIRES*1..4]->(other:Version)-[:VERSION_OF]->(p:Package)
WHERE p <> target
WITH target, p, count(DISTINCT host) AS sharedServices, size(hosts) AS total
WHERE sharedServices >= $minShared
RETURN p.name AS packageName,
       p.id   AS packageId,
       sharedServices,
       total  AS hostServiceCount,
       toFloat(sharedServices) / total AS coOccurrenceRatio
ORDER BY sharedServices DESC, packageName
LIMIT $limit
