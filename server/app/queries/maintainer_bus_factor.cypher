// Q3 — packages with a single maintainer without 2FA, inside the closure of
// a service in $tiers. Intersection of two traversals from opposite ends.
//
// Structure is forced by two CognoDB behaviours, both measured:
//  1. EXISTS { } around a variable-length pattern ALWAYS matches, so it
//     cannot be used to test reachability. Anti/semi-joins are done with
//     OPTIONAL MATCH + count instead.
//  2. Traversing once per (package, service) pair times out. So all risky
//     version ids are collected into ONE list and each service is traversed
//     a single time, then results are grouped back by package.
// params: tiers: list[str], limit: int
MATCH (m:Maintainer)-[:MAINTAINS]->(p:Package)
WHERE m.twoFactorEnabled = false
WITH p, collect(m) AS maintainers
WHERE size(maintainers) = 1
MATCH (p)<-[:VERSION_OF]-(v:Version)
WITH collect(DISTINCT v.id) AS riskyVersionIds

MATCH (s:Service) WHERE s.tier IN $tiers
MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(reached:Version)
WHERE reached.id IN riskyVersionIds

MATCH (reached)-[:VERSION_OF]->(p:Package)<-[:MAINTAINS]-(sole:Maintainer)
WHERE sole.twoFactorEnabled = false

WITH p, sole, collect(DISTINCT s) AS exposed
WITH p, sole, exposed,
     size([x IN exposed WHERE x.tier = 'critical']) AS criticalCount,
     // A recently-created account holding a widely-used package deep inside
     // critical services is the actual takeover signature — event-stream,
     // ua-parser-js. Ranking on reach alone buries it under packages that
     // are merely popular.
     sole.accountCreatedAt >= date($newAccountCutoff) AS newAccount
RETURN p.name            AS packageName,
       p.id              AS packageId,
       p.weeklyDownloads AS weeklyDownloads,
       sole.handle       AS maintainer,
       toString(sole.accountCreatedAt) AS maintainerSince,
       newAccount,
       size(exposed)     AS serviceCount,
       [x IN exposed | x.name] AS services,
       criticalCount
ORDER BY newAccount DESC, criticalCount DESC, weeklyDownloads DESC, serviceCount DESC
LIMIT $limit
