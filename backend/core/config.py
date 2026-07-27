from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    supabase_database_url: str = "sqlite+aiosqlite:///:memory:"
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    redis_url: str = "redis://localhost:6379/0"
    openai_api_key: str = ""
    github_app_id: str = ""
    github_webhook_secret: str = "dev-webhook-secret"
    github_private_key_path: str = ""
    github_dry_run: bool = True
    daily_budget_usd: float = 25.0
    confidence_threshold: float = 0.75
    embedding_dim: int = 256
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-large"


@lru_cache
def get_settings() -> Settings:
    return Settings()
