from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Query

from app.config import Settings, get_settings
from app.db.driver import get_driver
from app.repositories.advisory_repo import AdvisoryRepository
from app.repositories.graph_repo import GraphRepository
from app.repositories.package_repo import PackageRepository
from app.repositories.risk_repo import RiskRepository
from app.repositories.service_repo import ServiceRepository
from app.services.blast_radius import BlastRadiusService

SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_advisory_repo(settings: SettingsDep) -> AdvisoryRepository:
    return AdvisoryRepository(get_driver(), settings)


def get_service_repo(settings: SettingsDep) -> ServiceRepository:
    return ServiceRepository(get_driver(), settings)


def get_package_repo(settings: SettingsDep) -> PackageRepository:
    return PackageRepository(get_driver(), settings)


def get_risk_repo(settings: SettingsDep) -> RiskRepository:
    return RiskRepository(get_driver(), settings)


def get_graph_repo(settings: SettingsDep) -> GraphRepository:
    return GraphRepository(get_driver(), settings)


def get_blast_radius_service(
    settings: SettingsDep,
    advisories: Annotated[AdvisoryRepository, Depends(get_advisory_repo)],
) -> BlastRadiusService:
    return BlastRadiusService(advisories, settings.graph_node_limit)


def parse_scopes(
    scopes: Annotated[str, Query(pattern=r"^(runtime|dev)(,(runtime|dev))*$")] = "runtime",
) -> list[str]:
    """Whitelisted enum, not free text — it reaches a query parameter."""
    return sorted(set(scopes.split(",")))


ScopesDep = Annotated[list[str], Depends(parse_scopes)]
AdvisoryRepoDep = Annotated[AdvisoryRepository, Depends(get_advisory_repo)]
ServiceRepoDep = Annotated[ServiceRepository, Depends(get_service_repo)]
PackageRepoDep = Annotated[PackageRepository, Depends(get_package_repo)]
RiskRepoDep = Annotated[RiskRepository, Depends(get_risk_repo)]
GraphRepoDep = Annotated[GraphRepository, Depends(get_graph_repo)]
BlastRadiusDep = Annotated[BlastRadiusService, Depends(get_blast_radius_service)]
