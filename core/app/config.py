from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "mysql+pymysql://platform:platform@127.0.0.1:3306/compute_platform"
    scheduler_interval_seconds: float = 1

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
