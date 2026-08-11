from __future__ import annotations

from app.core.errors import EntityNotFoundError
from app.repositories.base import BaseRepository, QueryResult


class PackageRepository(BaseRepository):
    def list(
        self, *, q: str | None, ecosystem: str | None, skip: int, limit: int
    ) -> QueryResult:
        return self.run_read(
            "lookups/package_list",
            {"q": q, "ecosystem": ecosystem, "skip": skip, "limit": limit},
        )

    def count(self, *, q: str | None, ecosystem: str | None) -> int:
        result = self.run_read(
            "lookups/package_count", {"q": q, "ecosystem": ecosystem}
        )
        return int((result.first or {}).get("total", 0))

    def detail(self, package_id: str) -> QueryResult:
        result = self.run_read("lookups/package_detail", {"packageId": package_id})
        if not result.records:
            raise EntityNotFoundError("package", package_id)
        return result

    def dependents(self, package_id: str) -> QueryResult:
        return self.run_read("lookups/package_dependents", {"packageId": package_id})

    def co_occurring(self, package_id: str, min_shared: int, limit: int) -> QueryResult:
        return self.run_read(
            "package_cooccurrence",
            {"packageId": package_id, "minShared": min_shared, "limit": limit},
        )
