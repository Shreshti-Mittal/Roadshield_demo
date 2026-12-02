"""Application configuration for RoadShield backend."""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
DEFAULT_ENRICHED_SQLITE = ROOT_DIR / "data" / "processed" / "agra_road_segments_enriched.sqlite"
DEFAULT_ACCIDENTS_CSV = ROOT_DIR / "data" / "processed" / "cleaned_agra_accidents.csv"
DEFAULT_DB_PATH = ROOT_DIR / "backend" / "roadshield_app.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "RoadShield Intelligence API"
    APP_VERSION: str = "1.0.0-sem1"
    DATABASE_URL: str = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
    ENRICHED_SQLITE_PATH: str = str(DEFAULT_ENRICHED_SQLITE)
    ACCIDENTS_CSV_PATH: str = str(DEFAULT_ACCIDENTS_CSV)

    JWT_SECRET: str = "roadshield-sem1-dev-secret-change-in-prod"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    DEFAULT_ADMIN_USERNAME: str = "authority_admin"
    DEFAULT_ADMIN_PASSWORD: str = "RoadShield@Agra2026"

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "*"]


settings = Settings()
