# backend/src/config.py
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "TRANSCRIBE AI"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "SUPER_SECRET_TOKEN_SECURITY_COMPLIANCE_KEY_2026")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql://transcribe_admin:transcribe_secure_pass@db:5432/transcribe_db"
    )
    
    # Redis & Celery
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    
    # S3 Storage Configuration
    S3_ENDPOINT_url: str = os.getenv("S3_ENDPOINT_URL", "https://s3.amazonaws.com")
    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "mock_key")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "mock_secret")
    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME", "transcribe-ai-assets")

    class Config:
        case_sensitive = True

settings = Settings()