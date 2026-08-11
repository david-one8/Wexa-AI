from __future__ import annotations

from app.core.errors import EntityNotFoundError
from app.repositories.base import BaseRepository, QueryResult


class ServiceRepository(BaseRepository):
    def leaderboard(self) -> QueryResult:
        return self.run_read("estate_leaderboard")

    def profile(self, service_id: str, scopes: list[str]) -> QueryResult:
        result = self.run_read(
            "service_profile", {"serviceId": service_id, "scopes": scopes}
        )
        if not result.records:
            raise EntityNotFoundError("service", service_id)
        return result

    def dependencies(self, service_id: str, scopes: list[str]) -> QueryResult:
        return self.run_read(
            "lookups/service_dependencies", {"serviceId": service_id, "scopes": scopes}
        )

    def version_children(self, version_id: str, scopes: list[str]) -> QueryResult:
        return self.run_read(
            "lookups/version_children", {"versionId": version_id, "scopes": scopes}
        )

    def advisories(self, service_id: str, scopes: list[str]) -> QueryResult:
        return self.run_read(
            "lookups/service_advisories", {"serviceId": service_id, "scopes": scopes}
        )

    def scope_diff(self, service_id: str) -> QueryResult:
        return self.run_read("scope_diff", {"serviceId": service_id})
