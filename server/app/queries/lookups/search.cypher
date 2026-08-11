// Unified typeahead across four labels.
// params: q: str, limit: int
CALL {
  MATCH (a:Advisory)
  WHERE toLower(a.id) CONTAINS toLower($q) OR toLower(a.summary) CONTAINS toLower($q)
  RETURN a.id AS id, a.id AS name, a.summary AS detail, 'Advisory' AS kind,
         a.severity AS badge, a.cvssScore AS rank
  ORDER BY a.cvssScore DESC LIMIT 6
  UNION
  MATCH (s:Service) WHERE toLower(s.name) CONTAINS toLower($q)
  RETURN s.slug AS id, s.name AS name, s.description AS detail, 'Service' AS kind,
         s.tier AS badge, 100.0 AS rank
  ORDER BY s.name LIMIT 6
  UNION
  MATCH (p:Package) WHERE toLower(p.name) CONTAINS toLower($q)
  RETURN p.id AS id, p.name AS name, p.description AS detail, 'Package' AS kind,
         p.ecosystem AS badge, toFloat(p.weeklyDownloads) AS rank
  ORDER BY p.weeklyDownloads DESC LIMIT 6
  UNION
  MATCH (m:Maintainer) WHERE toLower(m.handle) CONTAINS toLower($q)
  RETURN m.id AS id, m.handle AS name, m.displayName AS detail, 'Maintainer' AS kind,
         CASE WHEN m.twoFactorEnabled THEN '2fa' ELSE 'no-2fa' END AS badge,
         50.0 AS rank
  ORDER BY m.handle LIMIT 4
}
RETURN id, name, detail, kind, badge, rank
LIMIT $limit
