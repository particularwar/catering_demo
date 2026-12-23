from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "CFK Catering API"
    app_version: str = "0.1.0"
    environment: str = "development"

    # WhatsApp
    whatsapp_verify_token: str = ""
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_api_version: str = "v27.0"

    # Google Calendar
    google_client_id: str = ""
    google_client_secret: str = ""
    google_calendar_client_key: str = "cfk"
    google_redirect_uri: str = (
        "http://localhost:8000/auth/google/callback"
    )

    # MOM / data.gov.sg
    data_gov_sg_api_key: str = ""

    mom_public_holidays_dataset_id: str = (
        "d_8ef23381f9417e4d4254ee8b4dcdb176"
    )

    mom_public_holidays_api_url: str = (
        "https://data.gov.sg/api/action/datastore_search"
    )

    # OneMap
    onemap_access_token: str = ""
    onemap_email: str = ""
    onemap_password: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

settings = Settings()