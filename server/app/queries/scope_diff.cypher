// Q9 — the same traversal under two path predicates. Answers "which of
// these can actually hurt production?"
//
// Same correction as Q10: the scope predicate applies to a path ending at
// Version. AFFECTED_BY has no `scope` property, so spanning it made the
// runtime set permanently empty.
// params: serviceId: str
MATCH (s:Service {id: $serviceId})
CALL {
  WITH s
  MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version))
  WHERE all(r IN relationships(path) WHERE r.scope = 'runtime')
  MATCH (v)-[:AFFECTED_BY]->(a:Advisory)
  RETURN collect(DISTINCT a.id) AS runtimeAdvisories
}
CALL {
  WITH s
  MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version))
  MATCH (v)-[:AFFECTED_BY]->(a:Advisory)
  RETURN collect(DISTINCT a.id) AS allAdvisories
}
RETURN runtimeAdvisories,
       [x IN allAdvisories WHERE NOT x IN runtimeAdvisories] AS devOnlyAdvisories,
       size(runtimeAdvisories) AS runtimeCount,
       size(allAdvisories) - size(runtimeAdvisories) AS devOnlyCount
