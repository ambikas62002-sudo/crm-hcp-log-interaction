from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://crmuser:crmpassword@localhost:5432/crm_hcp"
    GROQ_API_KEY: str = ""
    GROQ_MODEL_PRIMARY: str = "gemma2-9b-it"
    GROQ_MODEL_LARGE: str = "llama-3.3-70b-versatile"
    SECRET_KEY: str = "changeme_in_production"
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
