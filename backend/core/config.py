from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


def to_async_database_url(url: str) -> str:
    raw = (url or "").strip()
    if raw.startswith("postgres://"):
        raw = "postgresql://" + raw[len("postgres://") :]
    if raw.startswith("postgresql://") and "+asyncpg" not in raw:
        raw = "postgresql+asyncpg://" + raw[len("postgresql://") :]
    if "asyncpg" in raw and "ssl=" not in raw:
        raw += ("&" if "?" in raw else "?") + "ssl=require"
    return raw


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_PROJECT_ROOT / ".env", Path(".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    supabase_database_url: str = "sqlite+aiosqlite:///:memory:"
    supabase_url: str = ""
    supabase_publishable_key: str = ""
    supabase_service_role_key: str = ""
    redis_url: str = "redis://localhost:6379/0"
    openai_api_key: str = ""
    groq_api_key: str = ""
    google_api_key: str = ""
    github_app_id: str = ""
    github_token: str = ""
    github_webhook_secret: str = "dev-webhook-secret"
    github_private_key_path: str = ""
    github_dry_run: bool = True
    daily_budget_usd: float = 25.0
    confidence_threshold: float = 0.75
    embedding_dim: int = 256
    openai_model: str = "gpt-4o-mini"
    groq_model: str = "openai/gpt-oss-20b"
    embedding_model: str = "gemini-embedding-2"
    llm_mode: str = "auto"  # stub | auto | live
    enable_background_worker: bool = False
    cors_origins: str = "http://localhost:3000"
    internal_api_token: str = ""
    llm_timeout_s: float = 60.0
    llm_max_tokens: int = 4096

    def live_llm_enabled(self) -> bool:
        if self.llm_mode.strip().lower() == "stub":
            return False
        if self.llm_mode.strip().lower() == "live":
            return bool(self.groq_api_key)
        return bool(self.groq_api_key)

    def live_embeddings_enabled(self) -> bool:
        if self.llm_mode.strip().lower() == "stub":
            return False
        return bool(self.google_api_key)

    def database_persist_enabled(self) -> bool:
        url = (self.supabase_database_url or "").strip()
        if not url or ":memory:" in url:
            return False
        return url.startswith("postgres") or url.startswith("postgresql")

    def async_database_url(self) -> str:
        return to_async_database_url(self.supabase_database_url)

    def cors_origin_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        if self.app_env.strip().lower() == "production":
            return origins or ["http://localhost:3000"]
        return origins or ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
