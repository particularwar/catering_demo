from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "CFK Catering API"
    app_version: str = "0.1.0"
    environment: str = "development"
    whatsapp_verify_token: str = "7f9c2e4a8b1d6f305e9a2c4b8d7f1e3a"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
