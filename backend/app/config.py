from functools import lru_cache
from typing import Annotated, List

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Mission Control"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/mission_control"
    db_auto_migrate: bool = True
    auth_disabled: bool = True
    clerk_secret_key: str = ""
    clerk_jwt_issuer: str = ""
    cors_origins: Annotated[List[str], NoDecode] = ["http://localhost:5173"]
    demo_mode: bool = True
    openclaw_gateway_url: str = "ws://localhost:18789"
    openclaw_gateway_token: str = ""
    agent_runtime: str = "codex"
    openai_api_key: str = ""
    codex_model: str = "gpt-4.1"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5"
    anthropic_lead_model: str = "claude-opus-4-5"
    agency_agents_path: str = "./agency-agents-lib"
    internal_api_url: str = "http://localhost:8000"
    worker_log_level: str = "INFO"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | List[str]) -> List[str]:
        if isinstance(value, list):
            return value
        return [item.strip() for item in value.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
