// params: packageId
MATCH (p:Package {id: $packageId})
CALL {
  WITH p
  MATCH (p)<-[:VERSION_OF]-(v:Version)
  OPTIONAL MATCH (v)-[:AFFECTED_BY]->(a:Advisory)
  WITH v, collect(DISTINCT {id: a.id, severity: a.severity}) AS advs
  RETURN collect({
    id: v.id, version: v.version, publishedAt: toString(v.publishedAt),
    isDeprecated: v.isDeprecated, hasInstallScript: v.hasInstallScript,
    advisories: [x IN advs WHERE x.id IS NOT NULL]
  }) AS versions
}
CALL {
  WITH p
  MATCH (m:Maintainer)-[r:MAINTAINS]->(p)
  RETURN collect({
    handle: m.handle, role: r.role,
    twoFactorEnabled: m.twoFactorEnabled,
    accountCreatedAt: toString(m.accountCreatedAt)
  }) AS maintainers
}
CALL {
  WITH p
  MATCH (p)<-[:VERSION_OF]-(v:Version)-[:LICENSED_UNDER]->(l:License)
  RETURN collect(DISTINCT {id: l.id, category: l.category})[0] AS license
}
CALL {
  WITH p
  MATCH (p)<-[:VERSION_OF]-(v:Version)
  WITH collect(v.id) AS versionIds
  MATCH (s:Service)
  OPTIONAL MATCH (s)-[:DEPENDS_ON|REQUIRES*1..8]->(x:Version)
  WHERE x.id IN versionIds
  WITH s, count(x) AS hits WHERE hits > 0
  RETURN count(DISTINCT s) AS dependentServices
}
RETURN p.id AS id, p.name AS name, p.ecosystem AS ecosystem,
       p.description AS description, p.repoUrl AS repoUrl,
       p.weeklyDownloads AS weeklyDownloads, p.isDeprecated AS isDeprecated,
       versions, maintainers, license, dependentServices
