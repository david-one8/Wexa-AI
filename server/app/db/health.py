"""Database health probe.

Runs a real round trip. A health check that inspects a cached flag reports
green while every request 503s, which is the worst possible failure mode for
a hosted demo. See docs/Rules.md §6.5.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

import structlog
from neo4j.exceptions import AuthError, ConfigurationError, ServiceUnavailable

from app.config import Settings
from app.db.driver import get_driver

log = structlog.get_logger()


@dataclass(frozen=True)
class HealthReport:
    healthy: bool
    latency_ms: float | None
    code: str
    message: str
    detail: str | None = None


def check_database(settings: Settings) -> HealthReport:
    started = perf_counter()
    try:
        driver = get_driver()
        with driver.session(database=settings.cognodb_database) as session:
            value = session.run("RETURN 1 AS ok").single()
        latency_ms = round((perf_counter() - started) * 1000, 1)

        if value is None or value["ok"] != 1:
            return HealthReport(
                healthy=False,
                latency_ms=latency_ms,
                code="QUERY_FAILED",
                message="The database responded but the probe returned no result.",
            )

        return HealthReport(
            healthy=True,
            latency_ms=latency_ms,
            code="OK",
            message="Connected.",
        )

    except AuthError:
        return HealthReport(
            healthy=False,
            latency_ms=None,
            code="DB_CONFIG",
            message="The database rejected our credentials.",
            detail=f"Authentication failed for user '{settings.cognodb_user}' "
            f"at {settings.redacted_uri}.",
        )
    except ConfigurationError as exc:
        return HealthReport(
            healthy=False,
            latency_ms=None,
            code="DB_CONFIG",
            message="The database connection is misconfigured.",
            detail=str(exc),
        )
    except (ServiceUnavailable, OSError) as exc:
        return HealthReport(
            healthy=False,
            latency_ms=None,
            code="DB_UNREACHABLE",
            message="Can't reach the graph database.",
            detail=f"Connection to {settings.redacted_uri} failed: {type(exc).__name__}.",
        )
    except Exception as exc:  # noqa: BLE001
        log.exception("health.unexpected")
        return HealthReport(
            healthy=False,
            latency_ms=None,
            code="QUERY_FAILED",
            message="The health probe failed.",
            detail=type(exc).__name__,
        )
