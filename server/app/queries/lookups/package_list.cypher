// params: q, ecosystem, skip, limit
MATCH (p:Package)
WHERE ($q IS NULL OR toLower(p.name) CONTAINS toLower($q))
  AND ($ecosystem IS NULL OR p.ecosystem = $ecosystem)
OPTIONAL MATCH (p)<-[:VERSION_OF]-(v:Version)
WITH p, count(v) AS versionCount,
     size([x IN collect(v) WHERE exists((x)-[:AFFECTED_BY]->())]) AS vulnerableVersions
RETURN p.id AS id, p.name AS name, p.ecosystem AS ecosystem,
       p.description AS description, p.weeklyDownloads AS weeklyDownloads,
       p.isDeprecated AS isDeprecated, versionCount, vulnerableVersions
ORDER BY p.weeklyDownloads DESC, p.name
SKIP $skip LIMIT $limit
