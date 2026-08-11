MATCH (a:Advisory)
WHERE ($severity IS NULL OR a.severity = $severity)
  AND ($q IS NULL OR toLower(a.summary) CONTAINS toLower($q) OR toLower(a.id) CONTAINS toLower($q))
  AND ($exploitOnly = false OR a.exploitKnown = true)
RETURN count(a) AS total
