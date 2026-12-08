from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Policy Quote & Underwriting Engine"
    environment: str = "development"
    debug: bool = False

    # PostgreSQL (asyncpg)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/underwriting_db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    rate_cache_ttl_seconds: int = 300
    idempotency_ttl_seconds: int = 86400

    # Quote defaults
    quote_validity_hours: int = 48

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"


settings = Settings()
