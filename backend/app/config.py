"""
Configuration management for the AI Companion application.
Uses Pydantic Settings for type-safe configuration.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    """
    Application settings with type validation.
    Loads from environment variables or .env file.
    """

    # Application
    app_name: str = "AI_Companion"
    app_env: str = "development"
    app_port: int = 5000
    app_debug: bool = True

    # Database
    database_url: str = "sqlite:///./ai_companion.db"

    # Redis
    redis_url: str = "redis://localhost:6379/1"

    # JWT（必须与 Java 共用同一个 JWT_SECRET；Java 固定使用 HS512）
    jwt_secret_key: str = Field(default="", validation_alias="JWT_SECRET")
    jwt_algorithm: str = "HS512"
    jwt_access_token_expire_minutes: int = 120
    jwt_refresh_token_expire_days: int = 7

    # CORS（逗号分隔；不能与 credentials 搭配通配符）
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins string into list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }


# Global settings instance
settings = Settings()


# Global settings instance
settings = Settings()
