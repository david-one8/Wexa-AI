// Q10 — services ranked by weighted exposure.
//
// The scope predicate is applied to a path that ends at Version, NOT one
// that continues through AFFECTED_BY. That edge carries no `scope`
// property, so including it in the path made
// `all(r IN relationships(p) WHERE r.scope='runtime')` false for every
// service and scored the whole estate at zero.
//
// The 1/depth term is deliberate: a vulnerability in a direct dependency is
// more urgent than the same one six levels down. Weights are documented in
// services/scoring.py.
// NOTE: round() on CognoDB takes ONE argument — round(x*10)/10 for 1dp.
MATCH (vv:Version)-[:AFFECTED_BY]->(:Advisory)
WITH collect(DISTINCT vv.id) AS vulnIds

MATCH (s:Service)
OPTIONAL MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(v:Version))
WHERE v.id IN vulnIds
  AND all(r IN relationships(path) WHERE r.scope = 'runtime')
WITH s, v, length(path) AS depth

OPTIONAL MATCH (v)-[:AFFECTED_BY]->(a:Advisory)
WITH s, a, min(depth) AS depth

WITH s,
     count(DISTINCT a) AS advisoryCount,
     sum(CASE WHEN a IS NULL THEN 0.0 ELSE
           (CASE a.severity WHEN 'critical' THEN 10.0 WHEN 'high' THEN 5.0
                            WHEN 'moderate' THEN 2.0 ELSE 0.5 END)
           * (CASE WHEN a.exploitKnown THEN 2.0 ELSE 1.0 END)
           / (CASE WHEN depth IS NULL OR depth = 0 THEN 1.0 ELSE toFloat(depth) END)
         END) AS rawScore

OPTIONAL MATCH (t:Team)-[:RESPONSIBLE_FOR]->(s)
RETURN s.id AS serviceId, s.name AS serviceName, s.slug AS slug,
       s.tier AS tier, s.internetFacing AS internetFacing,
       s.directDependencyCount AS directCount, s.closureSize AS closureSize,
       t.name AS team,
       advisoryCount,
       round(rawScore
             * (CASE s.tier WHEN 'critical' THEN 2.0 WHEN 'high' THEN 1.5 ELSE 1.0 END)
             * (CASE WHEN s.internetFacing THEN 1.5 ELSE 1.0 END)
             * 10) / 10 AS riskScore
ORDER BY riskScore DESC, serviceName
