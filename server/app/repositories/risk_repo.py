from __future__ import annotations

from app.repositories.base import BaseRepository, QueryResult


class RiskRepository(BaseRepository):
    # Accounts created within a year of the dataset's fixed "today".
    NEW_ACCOUNT_CUTOFF = "2025-08-05"

    def bus_factor(self, tiers: list[str], limit: int) -> QueryResult:
        return self.run_read(
            "maintainer_bus_factor",
            {
                "tiers": tiers,
                "limit": limit,
                "newAccountCutoff": self.NEW_ACCOUNT_CUTOFF,
            },
        )

    def license_contamination(self, categories: list[str], limit: int) -> QueryResult:
        return self.run_read(
            "license_contamination", {"categories": categories, "limit": limit}
        )

    def choke_points(self, severities: list[str], limit: int) -> QueryResult:
        return self.run_read(
            "choke_points", {"severities": severities, "limit": limit}
        )
