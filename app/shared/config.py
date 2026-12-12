from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./lee_conmigo.db"

    gemma_service_url: str = "http://localhost:9000"
    gemma_model_id: str = "google/gemma-4-E2B-it"

    gemini_api_key: str = ""

    max_audio_seconds: int = 60
    min_audio_seconds: int = 3
    max_file_mb: int = 10

    allowed_origins: str = "*"

    api_version: str = "1.1.0"

    class Config:
        env_file = ".env"


settings = Settings()
