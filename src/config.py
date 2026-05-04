from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    daily_model: str
    reply_model: str

    sender_email: str
    recipient_email: str

    latitude: float
    longitude: float
    timezone: str

    daily_run_hour: int
    daily_run_minute: int
    email_poll_interval_minutes: int

    google_credentials_path: Path
    google_token_path: Path

    otel_endpoint: str
    traceloop_app_name: str

    db_path: Path


def _path(env_name: str, default: str) -> Path:
    raw = os.getenv(env_name, default)
    p = Path(raw)
    return p if p.is_absolute() else ROOT / p


def load_settings() -> Settings:
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise RuntimeError("OPENAI_API_KEY not set")

    return Settings(
        openai_api_key=openai_api_key,
        daily_model=os.getenv("DAILY_MODEL", "gpt-5-mini"),
        reply_model=os.getenv("REPLY_MODEL", "gpt-5"),
        sender_email=os.getenv("SENDER_EMAIL", "klixdevelops@gmail.com"),
        recipient_email=os.getenv("RECIPIENT_EMAIL", "klix18design@gmail.com"),
        latitude=float(os.getenv("LATITUDE", "40.7127")),
        longitude=float(os.getenv("LONGITUDE", "-74.0059")),
        timezone=os.getenv("TIMEZONE", "America/New_York"),
        daily_run_hour=int(os.getenv("DAILY_RUN_HOUR", "8")),
        daily_run_minute=int(os.getenv("DAILY_RUN_MINUTE", "0")),
        email_poll_interval_minutes=int(os.getenv("EMAIL_POLL_INTERVAL_MINUTES", "5")),
        google_credentials_path=_path("GOOGLE_CREDENTIALS_PATH", "credentials/credentials.json"),
        google_token_path=_path("GOOGLE_TOKEN_PATH", "credentials/token.json"),
        otel_endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318"),
        traceloop_app_name=os.getenv("TRACELOOP_APP_NAME", "weather-bro"),
        db_path=_path("DB_PATH", "state/weather_bro.sqlite"),
    )


SETTINGS = load_settings() if os.getenv("OPENAI_API_KEY") else None
