"""
Application configuration

Reads from environment variables or .env file
"""

import os
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings from environment"""

    # API
    API_VERSION: str = "v1"
    API_TITLE: str = "Medical Writer Pro API"

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/medical_writer"
    )

    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")

    # ChromaDB
    CHROMADB_URL: str = os.getenv("CHROMADB_URL", "http://localhost:8000")
    CHROMADB_API_KEY: Optional[str] = os.getenv("CHROMADB_API_KEY", None)

    # LLM / LiteLLM
    LITELLM_API_KEY: Optional[str] = os.getenv("LITELLM_API_KEY", None)
    LITELLM_API_BASE: Optional[str] = os.getenv(
        "LITELLM_API_BASE", "http://localhost:4000"
    )

    # LLM Model Selection
    DEFAULT_LLM_MODEL: str = os.getenv("DEFAULT_LLM_MODEL", "claude-opus")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")

    # Feature Flags
    USE_CHROMADB: bool = os.getenv("USE_CHROMADB", "true").lower() == "true"
    DUAL_WRITE_EMBEDDINGS: bool = (
        os.getenv("DUAL_WRITE_EMBEDDINGS", "false").lower() == "true"
    )

    # Hatchet
    HATCHET_API_URL: Optional[str] = os.getenv("HATCHET_API_URL", None)
    HATCHET_API_KEY: Optional[str] = os.getenv("HATCHET_API_KEY", None)

    # Supabase (for reference, actual auth handled by frontend)
    SUPABASE_URL: Optional[str] = os.getenv("SUPABASE_URL", None)
    SUPABASE_KEY: Optional[str] = os.getenv("SUPABASE_KEY", None)

    # JWT
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-secret-key-change-in-production")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # CORS
    CORS_ORIGINS: list = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost:8080",
    ]

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
