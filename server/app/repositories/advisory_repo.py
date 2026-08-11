from __future__ import annotations

from app.core.errors import EntityNotFoundError
from app.repositories.base import BaseRepository, QueryResult


class AdvisoryRepository(BaseRepository):
    def list(
        self,
        *,
        severity: str | None,
        q: str | None,
        exploit_only: bool,
        skip: int,
        limit: int,
    ) -> QueryResult:
        return self.run_read(
            "lookups/advisory_list",
            {
                "severity": severity,
                "q": q,
                "exploitOnly": exploit_only,
                "skip": skip,
                "limit": limit,
            },
        )

    def count(self, *, severity: str | None, q: str | None, exploit_only: bool) -> int:
        result = self.run_read(
            "lookups/advisory_count",
            {"severity": severity, "q": q, "exploitOnly": exploit_only},
        )
        return int((result.first or {}).get("total", 0))

    def detail(self, advisory_id: str) -> QueryResult:
        result = self.run_read("lookups/advisory_detail", {"advisoryId": advisory_id})
        if not result.records:
            raise EntityNotFoundError("advisory", advisory_id)
        return result

    def blast_radius(self, advisory_id: str, scopes: list[str]) -> QueryResult:
        return self.run_read(
            "blast_radius_by_advisory",
            {"advisoryId": advisory_id, "scopes": scopes},
        )

    def unexposed(self, advisory_id: str, scopes: list[str]) -> QueryResult:
        return self.run_read(
            "unexposed_services", {"advisoryId": advisory_id, "scopes": scopes}
        )

    def upgrade_path(self, version_id: str, advisory_id: str) -> QueryResult:
        return self.run_read(
            "upgrade_path", {"versionId": version_id, "advisoryId": advisory_id}
        )
