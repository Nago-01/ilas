from pathlib import Path
from typing import Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings


class AppConfig(BaseSettings):
    app_name: str = "ILAS"
    debug: bool = False
    environment: str = "development"
    
    database_url: str = Field(default="postgresql+asyncpg://postgres:postgres@localhost:5432/ilas")
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_key: str = ""
    
    groq_api_key: str = ""
    
    resend_api_key: str = ""
    email_from: str = "noreply@ilas.app"
    
    jwt_secret: str = "your-super-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60 * 24 * 7
    admin_emails: list[str] = Field(default=[])
    
    cors_origins: list[str] = Field(default=["http://localhost:5173", "http://localhost:3000"])
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


_config: AppConfig | None = None
_agents_config: dict[str, Any] | None = None


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = AppConfig()
    return _config


def load_agents_config() -> dict[str, Any]:
    global _agents_config
    if _agents_config is None:
        config_path = Path(__file__).parent.parent.parent / "config" / "agents_config.yaml"
        with open(config_path) as f:
            loaded = yaml.safe_load(f)
            _agents_config = loaded if loaded is not None else {}
    result = _agents_config
    assert result is not None
    return result


def get_agent_config(agent_name: str) -> dict[str, Any]:
    config = load_agents_config()
    return config.get(agent_name, {})
