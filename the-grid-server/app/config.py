from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/the_grid"
    client_origin: str = "http://localhost:5173"

    google_client_id: str
    jwt_secret: str
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    default_profile_picture: str = "/images/default-avatar.png"


settings = Settings()
