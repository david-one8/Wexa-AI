// Reverse reachability: every service that reaches this package, at any depth.
// params: packageId
MATCH (p:Package {id: $packageId})<-[:VERSION_OF]-(v:Version)
WITH collect(v) AS versions
MATCH (s:Service)
MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(t:Version))
WHERE t IN versions
WITH s, path, length(path) AS hops
ORDER BY hops
WITH s, collect({hops: hops, chain: [n IN nodes(path) WHERE n:Version | n.packageName]})[0] AS best
RETURN s.id AS serviceId, s.name AS serviceName, s.slug AS slug, s.tier AS tier,
       best.hops AS hops, best.chain AS chain
ORDER BY hops, serviceName
