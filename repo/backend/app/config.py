from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    openai_api_key: Optional[str] = None
    pyannote_auth_token: Optional[str] = None
    smtp_host: str = "smtp.example.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    recipient_email: str = "flood_control@example.com"
    
    class Config:
        env_file = ".env"


settings = Settings()
