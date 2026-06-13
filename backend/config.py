from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    secret_key: str = "change-me-to-a-random-secret-key"
    ai_base_url: str = "https://api.openai.com/v1"
    default_model: str = "gpt-4o-mini"
    data_dir: str = "/mnt/jzydisk/server_data"
    chroma_persist_dir: str = "/mnt/jzydisk/server_data/chromadb"
    access_token_expire_minutes: int = 1440

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings():
    return Settings()
