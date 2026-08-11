CALL { MATCH (n:Service) RETURN count(n) AS services }
CALL { MATCH (n:Package) RETURN count(n) AS packages }
CALL { MATCH (n:Version) RETURN count(n) AS versions }
CALL { MATCH (n:Advisory) RETURN count(n) AS advisories }
CALL { MATCH (n:Maintainer) RETURN count(n) AS maintainers }
CALL { MATCH ()-[r]->() RETURN count(r) AS relationships }
CALL { MATCH (n:Service) WHERE n.tier = 'critical' RETURN count(n) AS criticalServices }
CALL { MATCH (n:Advisory) WHERE n.severity = 'critical' RETURN count(n) AS criticalAdvisories }
CALL { MATCH (n:Advisory) WHERE n.exploitKnown RETURN count(n) AS exploitKnown }
RETURN services, packages, versions, advisories, maintainers, relationships,
       criticalServices, criticalAdvisories, exploitKnown
