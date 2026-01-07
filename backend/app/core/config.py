"""Application configuration using Pydantic Settings."""
from functools import lru_cache
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # App
    app_name: str = "Chandra OCR API"
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    
    # API
    api_v1_prefix: str = "/api/v1"
    
    # Database
    database_url: str = "postgresql+asyncpg://chandra:chandra_secret@localhost:5432/chandra_ocr"
    database_url_sync: str = "postgresql://chandra:chandra_secret@localhost:5432/chandra_ocr"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    
    # Chandra OCR
    chandra_method: str = "vllm"  # vllm or hf
    vllm_api_base: str = "http://localhost:8001/v1"
    vllm_model_name: str = "datalab-to/chandra"
    max_output_tokens: int = 8192
    
    # Storage
    storage_path: str = "./storage"
    upload_path: str = "./storage/uploads"
    output_path: str = "./storage/outputs"
    max_upload_size_mb: int = 100
    
    # Security
    secret_key: str = "your-super-secret-key-change-in-production"
    api_key_length: int = 32
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    
    # CORS
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
