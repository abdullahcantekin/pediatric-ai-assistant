from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Pediatrik AI Klinik Asistanı"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "supersecretjwtkey_pediatric_ai_2026_secure"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgrespassword@localhost:5433/pediatric_db"
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "neo4jpassword"
    CHROMA_PERSIST_DIR: str = "./data/processed/chroma_db"
    OPENAI_API_KEY: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()