from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../../.env", ".env"), extra="ignore")

    sarvam_api_key: str | None = None
    sarvam_mock: bool = True
    database_url: str = "mysql+aiomysql://app:app@localhost:3306/zeno"
    admin_database_url: str | None = None
    session_ttl_days: int = 30
    telemetry_salt: str | None = None
    intent_min_confidence: float = 0.6
    wake_phrase: str = "Hey Zeno"
    wake_phrase_variants: str = "hey zeno,hey xeno,hey zino,hey zenno,hey jeno"
    voice_seconds_per_day: int = 600
    cors_origins: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
