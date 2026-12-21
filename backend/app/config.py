from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.schemas.project import Mode


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm_mode: Mode = "demo"
    llm_provider: str = "ollama"
    llm_model: str = "gemma4:e4b"
    llm_api_key: SecretStr = SecretStr("")
    frontend_origin: str = "http://localhost:5173"
    max_request_length: int = Field(default=5000, gt=0)
    llm_timeout_seconds: float = Field(default=150, gt=0, le=300)


settings = Settings()
