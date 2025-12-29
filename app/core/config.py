from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    PROJECT_NAME: str = "Autonomous QA Agent"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    
    # Database
    POSTGRES_USER: str = "qa_agent"
    POSTGRES_PASSWORD: str = "arpit"
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: str = "5432"
    POSTGRES_DB: str = "qa_agent_db"
    
    # AI Models
    GEMINI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None
    
    # Browser
    HEADLESS: bool = True
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()
