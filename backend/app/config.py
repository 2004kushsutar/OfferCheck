from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "OfferCheck"
    app_version: str = "1.0.0"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    ydc_api_key: str = ""
    you_search_url: str = "https://ydc-index.io/v1/search"
    you_extract_url: str = "https://ydc-index.io/v1/extract"
    you_research_url: str = "https://api.you.com/v1/research"
    you_api_timeout_seconds: float = 45.0
    you_research_timeout_seconds: float = 90.0

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    groq_timeout_seconds: float = 30.0

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_timeout_seconds: float = 30.0

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "offercheck"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_request_body_bytes: int = 1_048_576
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def has_you_api_key(self) -> bool:
        key = (self.ydc_api_key or "").strip()
        return bool(key) and key != "your_you_com_api_key_here"

    @property
    def has_groq_api_key(self) -> bool:
        key = (self.groq_api_key or "").strip()
        return bool(key) and key != "your_groq_api_key_here"

    @property
    def has_gemini_api_key(self) -> bool:
        key = (self.gemini_api_key or "").strip()
        return bool(key) and key != "your_gemini_api_key_here"


@lru_cache
def get_settings() -> Settings:
    return Settings()
