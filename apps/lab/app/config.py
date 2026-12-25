from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="PUBLICSCOPE_",
        extra="ignore",
    )

    app_name: str = "PublicScope Lab"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b"
    search_results: int = 5
    request_timeout_seconds: float = 30.0
    database_path: str = ".publicscope/publicscope.sqlite3"
    article_cache_ttl_seconds: int = 21600


@lru_cache
def get_settings() -> Settings:
    return Settings()
