from datetime import timedelta, timezone

from pydantic_settings import BaseSettings, SettingsConfigDict


BANGLADESH = timezone(timedelta(hours=6))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/the_grid"
    client_origin: str = "http://localhost:5173"

    google_client_id: str
    jwt_secret: str
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    default_profile_picture: str = "/images/default-avatar.png"

    server_url: str = "http://localhost:8000"  # SSLCommerz calls back to this, so it must be public to test payments. Also in upload URLs
    upload_dir: str = "uploads"
    max_upload_mb: int = 10

    sslcommerz_store_id: str = ""
    sslcommerz_store_password: str = ""
    sslcommerz_sandbox: bool = True

    codeforces_api_key: str = ""  # only for the standings of gym and group contests
    codeforces_api_secret: str = ""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-helium"

    gmail_address: str = ""
    gmail_app_password: str = ""  # from https://myaccount.google.com/apppasswords, not the account's password


settings = Settings()
