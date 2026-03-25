from pydantic import BaseModel, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class HTTPTargetConfig(BaseModel):
    host: HttpUrl
    timeout: float = 120.0


class KafkaConfig(BaseModel):
    host: str
    port: int = 9092
    security_protocol: str = "PLAINTEXT"
    sasl_mechanism: str = ""
    sasl_username: str = ""
    sasl_password: str = ""

    @property
    def bootstrap_servers(self) -> str:
        return f"{self.host}:{self.port}"


class GRPCConfig(BaseModel):
    host: str = "localhost"
    port: int = 50051

    @property
    def target(self) -> str:
        return f"{self.host}:{self.port}"


class LoggingConfig(BaseModel):
    level: str = "INFO"
    format: str = "%(asctime)s %(levelname)s [%(name)s] %(message)s"


class LocustConfig(BaseModel):
    users: int = 10
    spawn_rate: float = 2.0
    run_time: str = "1m"
    stop_timeout: int = 30
    headless: bool = True
    html_report_path: str = "reports/locust-report.html"
    csv_report_path: str = "reports/locust-report"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter=".",
    )

    http_target: HTTPTargetConfig
    kafka: KafkaConfig
    grpc: GRPCConfig = GRPCConfig()
    logging: LoggingConfig = LoggingConfig()
    locust: LocustConfig = LocustConfig()


settings = Settings()  # type: ignore[missing-argument]
