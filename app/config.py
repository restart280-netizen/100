from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
    webhook_url: str = "http://localhost:8000/webhook"
    webhook_secret: str = "test_secret"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    rate_limit_requests: int = 10
    rate_limit_period: int = 60


settings = Settings()
