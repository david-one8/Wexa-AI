// Q4 — where copyleft enters, and which direct dependency let it in.
// Pre-filter the service set before paying for path construction: proving a
// path does NOT exist costs a full search, and most service/licence pairs
// have none. Cut p95 from 1509ms to 778ms.
// params: categories: list[str], limit: int
MATCH (lic:License) WHERE lic.category IN $categories
MATCH (v:Version)-[:LICENSED_UNDER]->(lic)
WITH collect(DISTINCT v.id) AS licensedIds

MATCH (s:Service)
OPTIONAL MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(probe:Version)
WHERE probe.id IN licensedIds
WITH s, licensedIds, count(probe) AS hits
WHERE hits > 0

MATCH path = shortestPath((s)-[:DEPENDS_ON|REQUIRES*1..8]->(c:Version))
WHERE c.id IN licensedIds
  AND all(r IN relationships(path) WHERE r.scope = 'runtime')
MATCH (c)-[:LICENSED_UNDER]->(lic:License)

WITH s, lic, c, path ORDER BY length(path)
WITH s, lic, collect({path: path, contaminant: c})[0] AS best

WITH s, lic, best.path AS path, best.contaminant AS contaminant,
     [n IN nodes(best.path) WHERE n:Version |
        {id: n.id, package: n.packageName, version: n.version}] AS chain

RETURN s.name       AS serviceName,
       s.slug       AS slug,
       s.tier       AS tier,
       lic.id       AS license,
       lic.category AS licenseCategory,
       contaminant.packageName AS contaminantPackage,
       contaminant.id          AS contaminantVersion,
       length(path) AS depth,
       head(chain).id AS enteredVia,
       chain
ORDER BY depth ASC, serviceName
LIMIT $limit
