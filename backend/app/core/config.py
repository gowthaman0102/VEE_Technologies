from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    app_name: str = "AI Media Intelligence"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = False
    oidc_issuer: str = ""
    oidc_audience: str = ""
    oidc_jwks_url: str = ""
    oidc_companies_claim: str = "company_ids"
    oidc_roles_claim: str = "roles"

    @property
    def requires_identity(self) -> bool:
        return bool(self.oidc_issuer) or self.app_env.lower() not in {"test", "development", "local"}

    cors_origins: str = ""

    database_url: str = (
        "postgresql+asyncpg://media_user@localhost:5432/media_intelligence"
    )

    newsapi_api_key: str | None = None
    newsapi_base_url: str = "https://newsapi.org/v2"
    newsapi_enabled: bool = False

    gdelt_enabled: bool = True
    gdelt_min_request_interval_seconds: float = 5.5

    openai_api_key: str | None = None

    embedding_provider: str = "sentence-transformers"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimensions: int = 384
    semantic_relevance_threshold: float = 0.45

    llm_provider: str = "ollama"
    llm_model: str = "qwen2.5:7b"
    ollama_base_url: str = "http://127.0.0.1:11434"
    llm_timeout_seconds: float = 120.0

    redis_url: str = "redis://127.0.0.1:6379/0"
    celery_broker_url: str = "redis://127.0.0.1:6379/0"
    celery_result_backend: str = "redis://127.0.0.1:6379/1"
    celery_task_default_queue: str = "media-intelligence"
    celery_task_time_limit_seconds: int = 300
    celery_task_soft_time_limit_seconds: int = 270

    alert_delivery_provider: str = "slack"
    alert_delivery_timeout_seconds: float = 10.0
    alert_delivery_max_retries: int = 3
    alert_max_age_hours: int = 24
    slack_webhook_url: str | None = None

    live_ingestion_interval_seconds: int = 60
    backfill_max_days: int = 90
    monitoring_timezone: str = "UTC"
    monitoring_starts: dict[int, str] = {}
    monitoring_zones: dict[int, str] = {}
    recovery_queue_name: str = "media-intelligence-recovery"
    recovery_interval_seconds: int = 30
    recovery_dispatch_limit: int = 6
    recovery_overlap_days: int = 3
    recovery_retry_limit: int = 5
    recovery_newsapi_budget: int = 0
    live_per_source_limit: int = 100
    live_max_age_days: int | None = None
    live_overlap_minutes: int = 120
    backfill_window_hours: int = 24
    backfill_queue_name: str = "media-intelligence-backfill"
    backfill_process_concurrency: int = 2
    backfill_process_per_hour: int = 120

    missed_report_max_daily: int = 30
    missed_report_max_weekly: int = 12
    missed_report_max_monthly: int = 3

    report_email_smtp_host: str | None = None
    report_email_smtp_port: int = 587
    report_email_smtp_username: str | None = None
    report_email_smtp_password: str | None = None
    report_email_from: str | None = None
    report_email_starttls: bool = True
    report_email_timeout_seconds: float = 15.0

    @property
    def effective_live_max_age_days(self) -> int:
        if self.live_max_age_days is None:
            return self.backfill_max_days
        return max(self.live_max_age_days, self.backfill_max_days)

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
