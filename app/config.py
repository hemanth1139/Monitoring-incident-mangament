import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    app_name: str = os.getenv(
        "APP_NAME", "Container Monitoring & Incident Management API"
    )
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    app_env: str = os.getenv("APP_ENV", "development")
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    log_level: str = os.getenv("LOG_LEVEL", "info")

    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://monitoring:monitoring@postgres:5432/monitoring",
    )
    worker_interval_seconds: int = int(os.getenv("WORKER_INTERVAL_SECONDS", "15"))
    request_timeout_seconds: float = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "5.0"))
    latency_threshold_ms: float = float(os.getenv("LATENCY_THRESHOLD_MS", "1000.0"))
    worker_metrics_port: int = int(os.getenv("WORKER_METRICS_PORT", "8001"))


settings = Settings()
