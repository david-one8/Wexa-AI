// params: advisoryId: str
MATCH (a:Advisory {id: $advisoryId})
OPTIONAL MATCH (a)-[:CLASSIFIED_AS]->(w:Weakness)
OPTIONAL MATCH (a)<-[af:AFFECTED_BY]-(v:Version)-[:VERSION_OF]->(p:Package)
WITH a, collect(DISTINCT {id: w.id, name: w.name}) AS weaknesses,
     collect(DISTINCT {
       versionId: v.id, version: v.version, package: p.name,
       packageId: p.id, fixedIn: af.fixedIn, introducedIn: af.introducedIn
     }) AS affected
RETURN a.id AS id, a.summary AS summary, a.details AS details,
       a.severity AS severity, a.cvssScore AS cvssScore,
       a.exploitKnown AS exploitKnown, a.referenceUrl AS referenceUrl,
       toString(a.publishedAt) AS publishedAt,
       [w IN weaknesses WHERE w.id IS NOT NULL] AS weaknesses,
       [x IN affected WHERE x.versionId IS NOT NULL] AS affectedVersions
