// Q7 depth-2 variant.
// openCypher cannot parameterise a variable-length bound, so each depth is
// a separate pre-written file selected by an int dict key. The user value
// never reaches query text. docs/Rules.md 3.1
//
// DIRECTED, deliberately. CognoDB enforces a 5s BFS budget and an
// undirected search over these types blew through it (2587ms and no result
// at depth 8); the directed form answers in ~330ms. Direction is also the
// honest semantics: dependency reach flows one way.
// params: fromId: str, toId: str
MATCH (a) WHERE a.id = $fromId
MATCH (b) WHERE b.id = $toId
MATCH path = allShortestPaths(
  (a)-[:DEPENDS_ON|REQUIRES|VERSION_OF|AFFECTED_BY|LICENSED_UNDER|PUBLISHED_BY*1..2]->(b)
)
RETURN [n IN nodes(path) | {
          id: n.id,
          label: head(labels(n)),
          name: coalesce(n.name, n.packageName, n.handle, n.summary, n.id),
          version: n.version
       }] AS nodes,
       [r IN relationships(path) | {
          type: type(r), scope: r.scope, range: r.declaredRange
       }] AS edges,
       length(path) AS hops
ORDER BY hops ASC
LIMIT 5
