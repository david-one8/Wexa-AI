// params: versionId, scopes
MATCH (parent:Version {id: $versionId})-[r:REQUIRES]->(v:Version)-[:VERSION_OF]->(p:Package)
WHERE r.scope IN $scopes
OPTIONAL MATCH (v)-[:AFFECTED_BY]->(a:Advisory)
WITH v, p, r, collect(DISTINCT {id: a.id, severity: a.severity}) AS advisories
CALL { WITH v MATCH (v)-[:REQUIRES]->(c:Version) RETURN count(c) AS childCount }
RETURN v.id AS versionId, v.version AS version, p.name AS packageName,
       p.id AS packageId, r.scope AS scope, r.declaredRange AS declaredRange,
       childCount,
       [x IN advisories WHERE x.id IS NOT NULL] AS advisories
ORDER BY size(advisories) DESC, p.name
