"""
配置管理
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    DEEPSEEK_URL: str

    DATABASE_URL: str

    REDIS_URL: str

    DEEPSEEK_API_KEY: str

    DEFAULT_MODEL: str = 'deepseek-v4'

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        extra="ignore"
    )


settings = Settings()
