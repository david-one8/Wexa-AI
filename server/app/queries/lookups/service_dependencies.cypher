// One level of the dependency tree, expanded on demand.
// params: serviceId, scopes: list[str]
MATCH (s:Service {id: $serviceId})-[d:DEPENDS_ON]->(v:Version)-[:VERSION_OF]->(p:Package)
WHERE d.scope IN $scopes
OPTIONAL MATCH (v)-[:AFFECTED_BY]->(a:Advisory)
WITH v, p, d, collect(DISTINCT {id: a.id, severity: a.severity}) AS advisories
CALL { WITH v MATCH (v)-[:REQUIRES]->(child:Version) RETURN count(child) AS childCount }
RETURN v.id AS versionId, v.version AS version, p.name AS packageName,
       p.id AS packageId, d.scope AS scope, d.declaredRange AS declaredRange,
       childCount,
       [x IN advisories WHERE x.id IS NOT NULL] AS advisories
ORDER BY size(advisories) DESC, p.name
