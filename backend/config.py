from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/marketpulse"
    SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-chars"
    USE_SQLITE: bool = True
    SNAPSHOT_DIR: str = "./snapshots"
    DEFAULT_SCRAPE_FREQUENCY_HOURS: int = 24
    SCRAPER_TIMEOUT_SECONDS: int = 15
    GOOGLE_API_KEY: str = ""
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ALGORITHM: str = "HS256"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

# Override DATABASE_URL for SQLite
if settings.USE_SQLITE:
    settings.DATABASE_URL = "sqlite:///./marketpulse.db"

# Ensure snapshot dir exists
os.makedirs(settings.SNAPSHOT_DIR, exist_ok=True)
os.makedirs("./generated_pdfs", exist_ok=True)
