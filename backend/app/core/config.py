"""
App-wide settings loaded from environment variables (.env).
Uses pydantic-settings so every config value is typed and validated at startup
rather than failing deep inside a request handler.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    groq_api_key: str
    groq_model: str = "llama-3.1-8b-instant"

    sendgrid_api_key: str
    sendgrid_from_email: str

    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str

    frontend_url: str = "http://localhost:5173"
    environment: str = "development"

    slot_hold_minutes: int = 5
    high_urgency_auto_reschedule: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
