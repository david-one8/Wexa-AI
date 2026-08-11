"""CognoDB driver lifecycle.

One Driver for the process, created in the FastAPI lifespan and closed on
shutdown so the free tier's connection budget is released cleanly.

CognoDB speaks openCypher over Bolt and works with the official Neo4j driver,
so this is the stock `neo4j` package pointed at a bolt+s:// URI — no custom
SDK and no HTTP-Cypher shim.
"""

from __future__ import annotations

import structlog
from neo4j import Driver, GraphDatabase
from neo4j.exceptions import AuthError, ConfigurationError, ServiceUnavailable

from app.config import Settings
from app.core.errors import DatabaseConfigError, DatabaseUnreachableError

log = structlog.get_logger()

_driver: Driver | None = None


def init_driver(settings: Settings) -> Driver:
    """Create the singleton driver.

    Deliberately does NOT raise when the database is unreachable. The API must
    start and serve a truthful 503 behind a designed error page; an API that
    refuses to boot when its database is asleep turns a recoverable outage
    into a deploy failure — and on a free tier, instances do sleep.

    See docs/Rules.md §6.4.
    """
    global _driver

    _driver = GraphDatabase.driver(
        settings.cognodb_uri,
        auth=(settings.cognodb_user, settings.cognodb_password.get_secret_value()),
        max_connection_pool_size=settings.max_connection_pool_size,
        connection_acquisition_timeout=settings.connection_acquisition_timeout,
        max_connection_lifetime=3600,
        keep_alive=True,
    )

    try:
        _driver.verify_connectivity()
        log.info(
            "db.connected",
            uri=settings.redacted_uri,
            database=settings.cognodb_database,
            pool_size=settings.max_connection_pool_size,
        )
    except AuthError:
        # Logged loudly because this is an operator error that no amount of
        # retrying will fix. The startup still completes so /api/health can
        # report it accurately instead of the process crash-looping.
        log.error(
            "db.auth_failed",
            uri=settings.redacted_uri,
            user=settings.cognodb_user,
            hint="Check COGNODB_PASSWORD. The username is 'cognodb'.",
        )
    except (ServiceUnavailable, OSError) as exc:
        log.warning(
            "db.unreachable_at_startup",
            uri=settings.redacted_uri,
            error=str(exc),
            hint="API will start and serve 503 until the instance responds.",
        )
    except Exception as exc:  # noqa: BLE001 — startup must never crash here
        log.error("db.startup_probe_failed", error=str(exc))

    return _driver


def get_driver() -> Driver:
    if _driver is None:
        raise DatabaseConfigError(
            "The database driver is not initialised.",
            detail="init_driver() was not called during application startup.",
        )
    return _driver


def close_driver() -> None:
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None
        log.info("db.closed")


def translate_driver_error(exc: Exception, settings: Settings) -> Exception:
    """Map a driver exception onto our taxonomy.

    Called from the repository layer so that nothing above it ever sees a
    neo4j.exceptions type. Host details are redacted before they can reach a
    response body. See docs/Rules.md §2.3 and §5.3.
    """
    if isinstance(exc, AuthError):
        return DatabaseConfigError(
            "The database rejected our credentials.",
            detail=f"Authentication failed for user '{settings.cognodb_user}' "
            f"at {settings.redacted_uri}.",
        )
    if isinstance(exc, ConfigurationError):
        return DatabaseConfigError(
            "The database connection is misconfigured.",
            detail=str(exc),
        )
    if isinstance(exc, ServiceUnavailable | OSError):
        return DatabaseUnreachableError(
            "Can't reach the graph database.",
            detail=f"Connection to {settings.redacted_uri} failed after "
            f"{settings.connection_acquisition_timeout}s.",
        )
    return exc
