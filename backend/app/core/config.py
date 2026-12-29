from functools import lru_cache
from typing import List, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "Orbit Screen — Resume Screening Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    MAX_UPLOAD_SIZE_MB: int = 10

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/resume_screening"
    SYNC_DATABASE_URL: str = "postgresql://postgres:postgres@db:5432/resume_screening"

    # Redis & Celery
    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/1"

    # Auth / JWT
    SECRET_KEY: str = "insecure-dev-secret-change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Default seed admin (optional, only created when no admin exists)
    FIRST_ADMIN_EMAIL: str = "admin@example.com"
    FIRST_ADMIN_PASSWORD: str = "ChangeMe123!"
    FIRST_ADMIN_NAME: str = "Platform Admin"

    # LLM Provider
    LLM_PROVIDER: Literal["openai", "anthropic", "groq"] = "openai"
    LLM_TIMEOUT_SECONDS: int = 60
    LLM_MAX_TOKENS: int = 2000
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"

    # Embeddings / Semantic matching
    EMBEDDING_PROVIDER: Literal["openai", "local", "disabled"] = "local"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    LOCAL_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSIONS: int = 384

    # Resume Parsing
    TEXTRACT_ENABLED: bool = False
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"

    # Storage
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    UPLOAD_DIR: str = "./uploads"
    S3_BUCKET_NAME: str = ""
    S3_ENDPOINT_URL: str = ""
    S3_REGION: str = "us-east-1"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @field_validator("LLM_PROVIDER", mode="before")
    @classmethod
    def lowercase_llm(cls, v: str) -> str:
        return v.lower().strip() if isinstance(v, str) else v

    @field_validator("EMBEDDING_PROVIDER", mode="before")
    @classmethod
    def lowercase_embed(cls, v: str) -> str:
        return v.lower().strip() if isinstance(v, str) else v

    @field_validator("STORAGE_BACKEND", mode="before")
    @classmethod
    def lowercase_storage(cls, v: str) -> str:
        return v.lower().strip() if isinstance(v, str) else v


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance for FastAPI Depends and worker usage."""
    return Settings()
