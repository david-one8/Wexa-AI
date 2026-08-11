"""Application configuration.

Every value comes from the environment. Nothing has a secret default, and a
missing required variable fails at import time with a named message rather
than surfacing as a KeyError on the first user request.

See docs/Rules.md §5.4.
"""

from functools import lru_cache
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ─── CognoDB connection ──────────────────────────────────────────────
    cognodb_uri: str = Field(
        ...,
        description="bolt+s:// URI from the CognoDB console",
    )
    cognodb_user: str = "cognodb"
    # SecretStr so the password cannot be logged, echoed into an error
    # response, or serialised into a debug dump. See docs/Rules.md §5.2.
    cognodb_password: SecretStr = Field(...)
    cognodb_database: str = "neo4j"

    # ─── Traversal limits, sized for the free c0 tier ────────────────────
    # 8 covers the 99th percentile of real dependency closure depth. A client
    # asking for more gets a 422 rather than hanging the instance.
    max_traversal_depth: int = Field(8, ge=1, le=8)
    query_timeout_seconds: int = Field(15, ge=1, le=60)
    graph_node_limit: int = Field(250, ge=10, le=1000)

    # ─── Driver pool ─────────────────────────────────────────────────────
    # Deliberately conservative against c0's 200-connection ceiling: two
    # uvicorn workers x 20 leaves room for the seeder and the console. The
    # real constraint is 0.5 vCPU, not connection count — a bigger pool would
    # only queue more work against the same core.
    max_connection_pool_size: int = Field(20, ge=1, le=100)
    connection_acquisition_timeout: int = Field(30, ge=1)

    # ─── Application ─────────────────────────────────────────────────────
    cache_ttl_seconds: int = 120
    # NoDecode: pydantic-settings would otherwise try to JSON-parse this from
    # the environment. We want a plain comma-separated string, handled by the
    # validator below.
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    log_level: str = "INFO"
    environment: str = "development"
    expose_query_source: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """Accept a comma-separated string from the environment."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("cognodb_uri")
    @classmethod
    def _check_scheme(cls, value: str) -> str:
        allowed = ("bolt://", "bolt+s://", "bolt+ssc://", "neo4j://", "neo4j+s://")
        if not value.startswith(allowed):
            raise ValueError(
                f"COGNODB_URI must start with one of {allowed}; got {value!r}. "
                "Copy the URI exactly as shown in the CognoDB console."
            )
        if "<" in value or ">" in value:
            raise ValueError(
                "COGNODB_URI still contains the <instance-id> placeholder. "
                "Replace it with your instance id from console.cognodb.com."
            )
        return value

    @property
    def redacted_uri(self) -> str:
        """The URI with its host obscured, safe for logs and error bodies."""
        scheme, _, rest = self.cognodb_uri.partition("://")
        _, _, domain = rest.partition(".")
        return f"{scheme}://***.{domain}" if domain else f"{scheme}://***"


@lru_cache
def get_settings() -> Settings:
    """Cached singleton. Raises ValidationError on misconfiguration."""
    return Settings()  # type: ignore[call-arg]
