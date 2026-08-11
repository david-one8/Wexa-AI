// Q2 — nearest release of $versionId not affected by $advisoryId, walking
// the SUPERSEDED_BY chain. length(path) is the number of releases to jump.
// params: versionId: str, advisoryId: str
MATCH (bad:Version {id: $versionId})
MATCH (adv:Advisory {id: $advisoryId})

OPTIONAL MATCH upgrade = (bad)-[:SUPERSEDED_BY*1..30]->(fix:Version)
WHERE NOT (fix)-[:AFFECTED_BY]->(adv) AND fix.isPrerelease = false
WITH bad, adv, fix, upgrade, length(upgrade) AS releasesAhead
ORDER BY releasesAhead ASC
LIMIT 1

OPTIONAL MATCH (parent)-[dep:DEPENDS_ON|REQUIRES]->(bad)
WITH bad, fix, releasesAhead, upgrade,
     collect({
       parentId: coalesce(parent.id, 'unknown'),
       parentKind: head(labels(parent)),
       parentName: coalesce(parent.name, parent.packageName),
       range: dep.declaredRange,
       scope: dep.scope
     }) AS pinnedBy

RETURN bad.id            AS fromId,
       bad.version       AS fromVersion,
       bad.packageName   AS packageName,
       fix.id            AS toId,
       fix.version       AS toVersion,
       releasesAhead,
       CASE WHEN upgrade IS NULL THEN false
            ELSE any(r IN relationships(upgrade) WHERE r.isBreaking) END AS crossesMajor,
       pinnedBy,
       size(pinnedBy)    AS parentCount
