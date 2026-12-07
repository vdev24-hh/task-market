from enum import StrEnum

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnv(StrEnum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: AppEnv = AppEnv.DEVELOPMENT

    DATABASE_URL: str
    DB_ECHO: bool = False

    SESSION_COOKIE_NAME: str = "session_id"
    SESSION_COOKIE_MAX_AGE: int = 60 * 60 * 24 * 30

    COOKIE_SECURE: bool = True

    PRIVACY_BASE_URL: str = ''
    PRIVACY_NAME: str = ''

    @model_validator(mode="after")
    def _validate_production_requirements(self) -> "Settings":
        if self.APP_ENV != AppEnv.PRODUCTION:
            return self

        if not self.COOKIE_SECURE:
            raise ValueError("COOKIE_SECURE must be True when APP_ENV=production")
        
        if not self.PRIVACY_BASE_URL:
            raise ValueError('PRIVACY_BASE_URL is required when APP_ENV=production')
        
        if not self.PRIVACY_NAME:
            raise ValueError('PRIVACY_NAME is required when APP_ENV=production')
        
        return self


settings = Settings()
