// params: severity (str|null), q (str|null), exploitOnly (bool), skip, limit
MATCH (a:Advisory)
WHERE ($severity IS NULL OR a.severity = $severity)
  AND ($q IS NULL OR toLower(a.summary) CONTAINS toLower($q) OR toLower(a.id) CONTAINS toLower($q))
  AND ($exploitOnly = false OR a.exploitKnown = true)
OPTIONAL MATCH (a)<-[:AFFECTED_BY]-(v:Version)-[:VERSION_OF]->(p:Package)
WITH a, collect(DISTINCT p.name) AS packages, count(DISTINCT v) AS affectedVersions
RETURN a.id AS id, a.summary AS summary, a.severity AS severity,
       a.cvssScore AS cvssScore, a.exploitKnown AS exploitKnown,
       toString(a.publishedAt) AS publishedAt,
       packages, affectedVersions
ORDER BY a.cvssScore DESC, a.publishedAt DESC
SKIP $skip LIMIT $limit
