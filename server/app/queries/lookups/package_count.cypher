MATCH (p:Package)
WHERE ($q IS NULL OR toLower(p.name) CONTAINS toLower($q))
  AND ($ecosystem IS NULL OR p.ecosystem = $ecosystem)
RETURN count(p) AS total
