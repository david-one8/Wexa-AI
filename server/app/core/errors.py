"""Application exception hierarchy and FastAPI handlers.

The brief asks for graceful handling when the database is unreachable. Meeting
that properly means distinguishing failures that look identical in a stack
trace but call for completely different user experiences: an unreachable
database should be retried, a bad password must NOT be, and a missing advisory
is a normal 404 view rather than an error at all.

Seven classes, seven HTTP codes, seven UI treatments.
See docs/TechSpecification.md §8 and docs/AppFlow.md §11.3.
"""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

log = structlog.get_logger()


class UnderstoryError(Exception):
    """Base class. Every error crossing the API boundary is one of these.

    `message` is written for a human and is what the UI displays.
    `detail`  is diagnostic, host-redacted, and shown only in a collapsible.
    `retryable` is what the client's retry policy reads — the client never
    infers retryability from a status code, because that inference is exactly
    where "retry a bad password forty times" bugs come from.
    """

    status_code: int = 500
    code: str = "INTERNAL"
    retryable: bool = False
    retry_after_ms: int | None = None

    def __init__(self, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail

    def body(self, request_id: str) -> dict[str, Any]:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "detail": self.detail,
                "retryable": self.retryable,
                "retryAfterMs": self.retry_after_ms,
                "requestId": request_id,
            }
        }


class DatabaseUnreachableError(UnderstoryError):
    """The instance is asleep, the network is down, or TLS failed.

    Retryable. The UI shows a persistent status bar, keeps any data already
    on screen marked stale, and polls /api/health with backoff.
    """

    status_code = 503
    code = "DB_UNREACHABLE"
    retryable = True
    retry_after_ms = 5000


class DatabaseConfigError(UnderstoryError):
    """Bad credentials or a malformed URI.

    Deliberately NOT retryable: hammering a wrong password is pointless and,
    on a free tier, actively harmful. This is an operator error, not a user
    error, and the UI says so.
    """

    status_code = 500
    code = "DB_CONFIG"
    retryable = False


class QueryTimeoutError(UnderstoryError):
    """A traversal exceeded QUERY_TIMEOUT_SECONDS.

    The UI offers a lower depth rather than a bare retry, because retrying the
    same depth-8 traversal on a 0.5 vCPU instance will time out again.
    """

    status_code = 504
    code = "QUERY_TIMEOUT"
    retryable = False


class QueryFailedError(UnderstoryError):
    """The database rejected or failed the statement."""

    status_code = 500
    code = "QUERY_FAILED"
    retryable = False


class EntityNotFoundError(UnderstoryError):
    """A normal outcome, not a fault. Renders as a designed not-found view."""

    status_code = 404
    code = "NOT_FOUND"
    retryable = False

    def __init__(self, kind: str, identifier: str) -> None:
        super().__init__(
            f"No {kind} with id {identifier!r}.",
            detail=f"{kind} lookup returned no rows.",
        )


class InvalidParameterError(UnderstoryError):
    """A parameter failed validation — including the traversal-depth whitelist."""

    status_code = 422
    code = "INVALID_PARAM"
    retryable = False

    def __init__(self, name: str, value: object) -> None:
        super().__init__(
            f"{name!r} is not a valid value.",
            detail=f"Received {value!r}.",
        )


class QueryNotRegisteredError(UnderstoryError):
    """A query name was requested that is not in the startup registry.

    The registry is an allow-list, so this is also the guard that keeps a
    path component from ever reaching the filesystem unvalidated.
    """

    status_code = 404
    code = "NOT_FOUND"
    retryable = False

    def __init__(self, name: str) -> None:
        super().__init__(f"No registered query named {name!r}.")


# ─────────────────────────────────────────────────────────────────────────
#  Handlers
# ─────────────────────────────────────────────────────────────────────────


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(UnderstoryError)
    async def _handle_known(request: Request, exc: UnderstoryError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "unknown")
        log.warning(
            "request.failed",
            code=exc.code,
            status=exc.status_code,
            message=exc.message,
            path=request.url.path,
            request_id=request_id,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.body(request_id),
            headers={"X-Request-Id": request_id},
        )

    @app.exception_handler(Exception)
    async def _handle_unknown(request: Request, exc: Exception) -> JSONResponse:
        """Last resort. No traceback ever crosses the API boundary."""
        request_id = getattr(request.state, "request_id", "unknown")
        log.exception("request.unhandled", path=request.url.path, request_id=request_id)
        fallback = UnderstoryError(
            "Something failed on the server.",
            detail="An unexpected error occurred. The request id below identifies it in the logs.",
        )
        return JSONResponse(
            status_code=500,
            content=fallback.body(request_id),
            headers={"X-Request-Id": request_id},
        )
