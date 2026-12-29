from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolved from this file so `start-dev` (cwd = backend/) still loads the repo .env.
_REPO_ROOT = Path(__file__).resolve().parents[3]
_ENV_FILES = (_REPO_ROOT / ".env", _REPO_ROOT / "backend" / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=tuple(str(path) for path in _ENV_FILES),
        extra="ignore",
    )

    sarvam_api_key: str | None = None
    sarvam_mock: bool = True
    database_url: str = "postgresql://zeno:zeno@localhost:5432/zeno"
    database_url_unpooled: str | None = None  # for migrations, past Neon's pooler
    session_ttl_days: int = 30
    login_max_attempts: int = 5
    intent_min_confidence: float = 0.6
    voice_seconds_per_day: int = 600
    companion_calls_per_minute: int = 20
    speech_chars_per_day: int = 6000
    global_speech_chars_per_day: int = 40_000
    companion_idle_minutes: int = 10
    cors_origins: str = ""
    # Across all users, so one busy day can't empty the Sarvam balance.
    global_voice_seconds_per_day: int = 3600
    global_companion_calls_per_day: int = 1000
    signups_per_day: int = 100
    cron_secret: str | None = None
    telemetry_salt: str | None = None  # hashes user IDs and daily visitors
    global_telemetry_per_day: int = 20_000
    # Spotted on the user's device. Words need an entry in services/companion/voice.py.
    wake_phrase: str = "Hey Zeno"
    wake_phrase_variants: str = "hey xeno,hey zino,hey zenno,hi zeno,hello zeno,okay zeno,yo zeno"
    wake_pause_ms: int = 2500  # quiet that ends a command


@lru_cache
def get_settings() -> Settings:
    return Settings()
