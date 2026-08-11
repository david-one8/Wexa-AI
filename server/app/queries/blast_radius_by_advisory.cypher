// Q1 — every service that can reach a version affected by $advisoryId,
// with the shortest connecting chain.
// params: advisoryId: str, scopes: list[str]
MATCH (adv:Advisory {id: $advisoryId})<-[:AFFECTED_BY]-(vuln:Version)
WITH collect(DISTINCT vuln) AS vulnVersions

MATCH (s:Service)
MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(target:Version))
WHERE target IN vulnVersions
  AND all(r IN relationships(path) WHERE r.scope IN $scopes)

WITH s, path, target, length(path) AS hops
ORDER BY hops ASC

WITH s,
     collect({
       hops: hops,
       target: target.id,
       chain: [n IN nodes(path) WHERE n:Version |
                 {id: n.id, package: n.packageName, version: n.version}]
     }) AS routes

WITH s, routes[0] AS shortest, size(routes) AS pathCount

OPTIONAL MATCH (t:Team)-[:RESPONSIBLE_FOR]->(s)

RETURN s.id           AS serviceId,
       s.name         AS serviceName,
       s.slug         AS slug,
       s.tier         AS tier,
       s.internetFacing AS internetFacing,
       t.name         AS team,
       shortest.hops  AS hops,
       shortest.chain AS chain,
       shortest.target AS vulnerableVersion,
       head(shortest.chain).id AS introducedBy,
       pathCount
ORDER BY
  CASE s.tier WHEN 'critical' THEN 0 WHEN 'high' THEN 1 ELSE 2 END,
  s.internetFacing DESC,
  hops ASC
