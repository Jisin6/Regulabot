"""Central settings, loaded once from .env so no value is hardcoded elsewhere."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str

    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""

    embed_model: str = "BAAI/bge-small-en-v1.5"
    embed_dim: int = 384

    chunk_tokens: int = 500
    chunk_overlap: int = 50

    top_k_retrieve: int = 20
    top_k_context: int = 5
    min_score: float = 0.0

    api_url: str = "http://localhost:8000"


settings = Settings()
