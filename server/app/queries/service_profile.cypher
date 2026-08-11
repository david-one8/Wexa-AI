// Q8 — one anchor, four independent subqueries, ONE round trip.
// At a ~330 ms network floor this saves ~1s over four separate queries.
// params: serviceId: str, scopes: list[str]
MATCH (s:Service {id: $serviceId})
OPTIONAL MATCH (t:Team)-[:RESPONSIBLE_FOR]->(s)

CALL {
  WITH s
  MATCH (s)-[d:DEPENDS_ON]->(v:Version)
  RETURN count(d) AS directCount
}
CALL {
  WITH s
  MATCH p = (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)
  WHERE all(r IN relationships(p) WHERE r.scope IN $scopes)
  RETURN count(DISTINCT v) AS closureSize, max(length(p)) AS maxDepth
}
CALL {
  WITH s
  MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)-[:AFFECTED_BY]->(a:Advisory)
  RETURN count(DISTINCT a) AS advisoryCount,
         sum(CASE WHEN a.severity = 'critical' THEN 1 ELSE 0 END) AS criticalCount,
         max(a.cvssScore) AS worstCvss
}
CALL {
  WITH s
  MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version)
  WHERE v.isDeprecated = true OR v.hasInstallScript = true
  RETURN count(DISTINCT v) AS riskySignalCount
}

RETURN s.id AS serviceId, s.name AS serviceName, s.slug AS slug,
       s.description AS description, s.tier AS tier,
       s.internetFacing AS internetFacing, s.language AS language,
       s.repoUrl AS repoUrl, toString(s.lastDeployedAt) AS lastDeployedAt,
       t.name AS team, t.slackChannel AS slack,
       directCount, closureSize, maxDepth,
       advisoryCount, criticalCount, worstCvss, riskySignalCount
