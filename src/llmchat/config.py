from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    openai_api_key: str
    database_url: str
    redis_url: str
    qdrant_url: str
    rag_service_url: str = "http://127.0.0.1:8100"
    stm_window_size: int = 20
    debug: bool = False


settings = Settings()
