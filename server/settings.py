from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    ENV: str = "production"
    DEBUG: bool = False
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite:///output/app.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    # AI APIs
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    OPENAI_API_KEY: Optional[str] = None

    # Search APIs
    TAVILY_API_KEY: Optional[str] = None
    SERPAPI_KEY: Optional[str] = None
    SERPER_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    GOOGLE_SEARCH_ENGINE_ID: Optional[str] = None
    SCRAPINGBEE_KEY: Optional[str] = None
    ZENSERP_KEY: Optional[str] = None

    # Optional
    PERPLEXITY_KEY: Optional[str] = None
    DATAFORSEO_LOGIN: Optional[str] = None
    DATAFORSEO_PASSWORD: Optional[str] = None

    # Admin
    ADMIN_EMAIL: str = "admin@moharek.com"
    ADMIN_PASSWORD: str = "change_me_in_production"

    # Output
    OUTPUT_DIR: str = "./output"

    # Limits
    MAX_CRAWL_PAGES: int = 50
    API_RATE_LIMIT: str = "30/minute"
    API_FAILURE_THRESHOLD: int = 5
    API_RECOVERY_TIMEOUT_SEC: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


config = Settings()
