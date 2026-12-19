from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "TalentX"
    APP_ENV: str = "development"

    MONGODB_URI: str
    MONGODB_DB_NAME: str = "talentx_db"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
