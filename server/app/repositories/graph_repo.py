from __future__ import annotations


from app.core.errors import InvalidParameterError
from app.repositories.base import BaseRepository, QueryResult

# openCypher cannot parameterise a variable-length upper bound, so each depth
# is a separate pre-written file. The user-supplied value is an int used as a
# dict key and never reaches query text. docs/Rules.md 3.1
_DEPTH_VARIANTS: dict[int, str] = {
    depth: f"shortest_paths_between/depth_{depth}" for depth in range(2, 9)
}


class GraphRepository(BaseRepository):
    def shortest_paths(self, from_id: str, to_id: str, max_depth: int) -> QueryResult:
        if not isinstance(max_depth, int) or isinstance(max_depth, bool):
            raise InvalidParameterError("maxDepth", max_depth)
        query_name = _DEPTH_VARIANTS.get(max_depth)
        if query_name is None:
            raise InvalidParameterError("maxDepth", max_depth)
        return self.run_read(query_name, {"fromId": from_id, "toId": to_id})

    def search(self, term: str, limit: int) -> QueryResult:
        return self.run_read("lookups/search", {"q": term, "limit": limit})

    def estate_stats(self) -> QueryResult:
        return self.run_read("lookups/estate_stats")
