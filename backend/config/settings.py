"""
PersonaShield-X — Central settings via Pydantic v2 BaseSettings.
All values sourced from environment variables with sane defaults.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── App ────────────────────────────────────────────────────────────────
    APP_NAME: str = "PersonaShield-X"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # ── Server ─────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:3001"]

    # ── Security ───────────────────────────────────────────────────────────
    SECRET_KEY: str = Field(..., min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    API_KEY_PREFIX: str = "psx_"
    BCRYPT_ROUNDS: int = 12

    # ── Database ───────────────────────────────────────────────────────────
    DATABASE_URL: PostgresDsn
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_ECHO: bool = False

    # ── Redis ──────────────────────────────────────────────────────────────
    REDIS_URL: RedisDsn = "redis://localhost:6379/0"  # type: ignore
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # ── ML / Models ────────────────────────────────────────────────────────
    MODEL_CACHE_DIR: str = "./models/cache"
    EMBEDDING_MODEL: str = "sentence-transformers/all-mpnet-base-v2"
    CLASSIFIER_MODEL: str = "microsoft/deberta-v3-base"
    TOXICITY_MODEL: str = "unitary/toxic-bert"
    MAX_SEQUENCE_LENGTH: int = 512
    INFERENCE_BATCH_SIZE: int = 32
    DEVICE: str = "cuda"  # "cpu" for non-GPU

    # ── LLM Gateway ────────────────────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    MISTRAL_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    LOCAL_LLM_BASE_URL: str = "http://localhost:8080"
    LLM_TIMEOUT_SECONDS: int = 30
    LLM_MAX_RETRIES: int = 3

    # ── Observability ──────────────────────────────────────────────────────
    PROMETHEUS_PORT: int = 9090
    OTEL_ENDPOINT: str = "http://otel-collector:4317"
    SENTRY_DSN: str = ""

    # ── Object Storage ─────────────────────────────────────────────────────
    S3_BUCKET: str = "personashield-x"
    S3_ENDPOINT_URL: str = ""  # MinIO endpoint or AWS
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"

    # ── Feature Flags ──────────────────────────────────────────────────────
    ENABLE_REAL_TIME_BLOCKING: bool = True
    ENABLE_EMBEDDING_DEFENSE: bool = True
    ENABLE_AUTO_REPORTS: bool = True
    ENABLE_TRITON_INFERENCE: bool = False  # requires NVIDIA Triton

    @field_validator("DEVICE")
    @classmethod
    def validate_device(cls, v: str) -> str:
        import torch
        if v == "cuda" and not torch.cuda.is_available():
            return "cpu"
        return v

    model_config = {"env_file": ".env", "case_sensitive": True}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
