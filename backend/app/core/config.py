from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from functools import lru_cache
from typing import List, Optional
from pathlib import Path


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://seo_user:ADMIN@localhost:5432/seo_db"
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    secret_key: str = "dev-secret-key-change-in-production-minimum-32-chars"
    api_key: Optional[str] = None  # Optional API key; if unset in dev, auth is skipped
    
    # ML Directories  
    ml_models_dir: str = "/app/ml_models"
    training_data_dir: str = "/app/training_data"
    
    # Celery
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    
    # App settings
    debug: bool = False
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:8000"]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        protected_namespaces=(),
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
