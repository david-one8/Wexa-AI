from __future__ import annotations

from typing import Any

from app.repositories.advisory_repo import AdvisoryRepository
from app.services.scoring import service_risk


def _graph_from_paths(
    rows: list[dict[str, Any]], node_limit: int
) -> dict[str, Any]:
    """Union of the returned paths, deduplicated.

    Every node on the canvas is on a route to the vulnerability — nothing
    decorative is drawn.
    """
    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[tuple[str, str], dict[str, Any]] = {}
    truncated = False

    for row in rows:
        chain = row.get("chain") or []
        service_id = row["serviceId"]
        nodes.setdefault(
            service_id,
            {
                "id": service_id,
                "label": "Service",
                "name": row["serviceName"],
                "tier": row.get("tier"),
                "depth": 0,
            },
        )

        previous = service_id
        for index, hop in enumerate(chain, start=1):
            if len(nodes) >= node_limit:
                truncated = True
                break
            hop_id = hop["id"]
            is_target = hop_id == row.get("vulnerableVersion")
            existing = nodes.get(hop_id)
            if existing is None:
                nodes[hop_id] = {
                    "id": hop_id,
                    "label": "Version",
                    "name": hop["package"],
                    "version": hop["version"],
                    "depth": index,
                    "vulnerable": is_target,
                }
            else:
                existing["depth"] = min(existing["depth"], index)
                existing["vulnerable"] = existing.get("vulnerable") or is_target

            edges.setdefault(
                (previous, hop_id),
                {
                    "source": previous,
                    "target": hop_id,
                    "type": "DEPENDS_ON" if index == 1 else "REQUIRES",
                },
            )
            previous = hop_id

    return {
        "nodes": list(nodes.values()),
        "edges": list(edges.values()),
        "truncated": truncated,
    }


class BlastRadiusService:
    def __init__(self, advisories: AdvisoryRepository, node_limit: int) -> None:
        self._advisories = advisories
        self._node_limit = node_limit

    def compute(
        self, advisory_id: str, scopes: list[str]
    ) -> tuple[dict[str, Any], Any]:
        detail = self._advisories.detail(advisory_id)
        advisory = detail.records[0]

        result = self._advisories.blast_radius(advisory_id, scopes)
        rows = result.records

        exposed = []
        for row in rows:
            exposed.append(
                {
                    **row,
                    "riskScore": service_risk(
                        severity=advisory["severity"],
                        exploit_known=bool(advisory["exploitKnown"]),
                        depth=row.get("hops"),
                        tier=row.get("tier") or "standard",
                        internet_facing=bool(row.get("internetFacing")),
                    ),
                }
            )
        exposed.sort(key=lambda r: (-r["riskScore"], r["hops"], r["serviceName"]))

        unexposed = self._advisories.unexposed(advisory_id, scopes)
        hops = [r["hops"] for r in rows if r.get("hops") is not None]

        payload = {
            "advisory": {
                "id": advisory["id"],
                "summary": advisory["summary"],
                "severity": advisory["severity"],
                "cvssScore": advisory["cvssScore"],
                "exploitKnown": advisory["exploitKnown"],
                "publishedAt": advisory["publishedAt"],
                "weaknesses": advisory.get("weaknesses") or [],
                "referenceUrl": advisory.get("referenceUrl"),
                "affectedVersions": advisory.get("affectedVersions") or [],
            },
            "summary": {
                "servicesExposed": len(exposed),
                "servicesTotal": len(exposed) + len(unexposed.records),
                "criticalTierExposed": sum(1 for r in exposed if r["tier"] == "critical"),
                "internetFacingExposed": sum(1 for r in exposed if r["internetFacing"]),
                "minHops": min(hops) if hops else None,
                "maxHops": max(hops) if hops else None,
                "scopes": scopes,
            },
            "exposed": exposed,
            "unexposed": unexposed.records,
            "unexposedCount": len(unexposed.records),
            "graph": _graph_from_paths(rows, self._node_limit),
        }
        return payload, result
