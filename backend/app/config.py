"""
App settings.

Values are read from the ".env" file (or environment variables), so secrets and
URLs are never hard-coded in the source code.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./queueless.db"
    jwt_secret: str = "dev-only-secret-please-change-in-env-file-0123456789"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    flask_service_url: str = "http://127.0.0.1:5001"
    frontend_url: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
