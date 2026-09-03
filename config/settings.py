"""Runtime settings loaded from environment variables and an optional ``.env`` file.

Nested sections use a double underscore, e.g. ``KAFKA__BOOTSTRAP_SERVERS``, ``GRPC__TARGET``
or ``HTTP__TIMEOUT``. Sections a scenario does not use may stay unset: a gRPC-only run does not
need any ``KAFKA__*`` variables. Call :func:`get_settings` instead of instantiating
:class:`Settings` so the ``.env`` file is read once per process.

The HTTP base URL is deliberately *not* part of these settings. It comes from Locust's own
``--host`` option (``host =`` in ``locust.conf`` or the ``LOCUST_HOST`` variable), which Locust
already validates, propagates to workers and shows in the web UI and reports.
"""

from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


LibrdkafkaConfig = dict[str, str | int | float | bool]
"""Configuration dictionary accepted by confluent-kafka clients."""


class SettingsError(RuntimeError):
    """Raised when a scenario needs a settings section that is not configured."""


class HttpSettings(BaseModel):
    """HTTP client tuning. The base URL comes from Locust ``--host``."""

    timeout: float = Field(default=10.0, gt=0, description="Per-request timeout in seconds.")
    verify_ssl: bool = Field(default=True, description="Verify TLS certificates.")


class KafkaSettings(BaseModel):
    """Connection settings for the Kafka producer (librdkafka)."""

    bootstrap_servers: str = Field(description="Comma-separated ``host:port`` list.")
    security_protocol: Literal["PLAINTEXT", "SSL", "SASL_PLAINTEXT", "SASL_SSL"] = "PLAINTEXT"
    sasl_mechanism: str | None = Field(default=None, description="e.g. PLAIN, SCRAM-SHA-256, SCRAM-SHA-512.")
    sasl_username: str | None = None
    sasl_password: SecretStr | None = None
    linger_ms: int = Field(default=5, ge=0, description="Batching delay; 0 disables batching.")
    delivery_timeout_ms: int = Field(default=30_000, gt=0, description="librdkafka ``message.timeout.ms``.")
    ensure_topics: bool = Field(
        default=False,
        description="Create the scenario's topics on test start (for local brokers with admin rights).",
    )

    def to_librdkafka_config(self) -> LibrdkafkaConfig:
        """Connection-level librdkafka properties shared by producers and admin clients."""
        config: LibrdkafkaConfig = {
            "bootstrap.servers": self.bootstrap_servers,
            "security.protocol": self.security_protocol,
        }
        if self.sasl_mechanism:
            config["sasl.mechanism"] = self.sasl_mechanism
            if self.sasl_username is not None:
                config["sasl.username"] = self.sasl_username
            if self.sasl_password is not None:
                config["sasl.password"] = self.sasl_password.get_secret_value()
        return config

    def to_producer_config(self) -> LibrdkafkaConfig:
        """Full librdkafka configuration for a producer."""
        return {
            **self.to_librdkafka_config(),
            "linger.ms": self.linger_ms,
            "message.timeout.ms": self.delivery_timeout_ms,
        }


class GrpcSettings(BaseModel):
    """Connection settings for gRPC clients."""

    target: str = Field(description="gRPC target string, e.g. ``localhost:50051``.")
    timeout: float = Field(default=5.0, gt=0, description="Per-RPC deadline in seconds.")
    use_tls: bool = Field(default=False, description="Use a TLS channel with system root certificates.")


class Settings(BaseSettings):
    """Top-level settings container. Every section is optional except ``http`` defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    http: HttpSettings = Field(default_factory=HttpSettings)
    kafka: KafkaSettings | None = None
    grpc: GrpcSettings | None = None

    def require_kafka(self) -> KafkaSettings:
        """Return Kafka settings or explain which variable is missing."""
        if self.kafka is None:
            raise SettingsError(
                "Kafka settings are not configured: set KAFKA__BOOTSTRAP_SERVERS "
                "(and KAFKA__SECURITY_PROTOCOL / KAFKA__SASL_* if needed), see .env.example"
            )
        return self.kafka

    def require_grpc(self) -> GrpcSettings:
        """Return gRPC settings or explain which variable is missing."""
        if self.grpc is None:
            raise SettingsError(
                "gRPC settings are not configured: set GRPC__TARGET (e.g. localhost:50051), see .env.example"
            )
        return self.grpc


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load settings once per process. Use ``get_settings.cache_clear()`` in tests."""
    return Settings()
