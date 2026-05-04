from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Callable
from zoneinfo import ZoneInfo

import httpx
from langchain_core.tools import tool

from src.calendar_client import list_events_for_date
from src.config import load_settings
from src.gmail_client import reply_to, send_new

log = logging.getLogger(__name__)

_OPEN_METEO_BASE = "https://api.open-meteo.com/v1/forecast"


@tool
def get_today() -> str:
    """Return today's date and day-of-week in the user's local timezone.

    Returns JSON like:
      {"date": "2026-05-03", "day_of_week": "Sunday", "timezone": "America/New_York"}
    """
    settings = load_settings()
    now = datetime.now(ZoneInfo(settings.timezone))
    return json.dumps(
        {
            "date": now.date().isoformat(),
            "day_of_week": now.strftime("%A"),
            "timezone": settings.timezone,
        }
    )


@tool
def get_weather() -> str:
    """Fetch today's weather forecast from Open-Meteo for the configured location.

    Returns a JSON blob with `current`, `hourly`, and `daily` sections covering
    temperature, precipitation, wind, UV, and weather codes.
    """
    settings = load_settings()
    params = {
        "latitude": settings.latitude,
        "longitude": settings.longitude,
        "timezone": settings.timezone,
        "current": "temperature_2m,precipitation,rain,showers,snowfall,apparent_temperature,relative_humidity_2m",
        "hourly": "temperature_2m,cloud_cover,precipitation,precipitation_probability,wind_speed_10m,apparent_temperature,relative_humidity_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,sunrise,sunset,daylight_duration,sunshine_duration,rain_sum,showers_sum,snowfall_sum,wind_speed_10m_max,apparent_temperature_min,apparent_temperature_max,uv_index_max,weather_code",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
    }
    r = httpx.get(_OPEN_METEO_BASE, params=params, timeout=15.0)
    r.raise_for_status()
    return r.text


@tool
def get_calendar_events(date: str) -> str:
    """List Google Calendar events for the given date (ISO YYYY-MM-DD).

    Returns a JSON list of events (summary, start, end, location, description).
    Calendar events take priority over the static weekly schedule when in conflict.
    """
    try:
        events = list_events_for_date(date)
    except Exception as e:  # noqa: BLE001
        log.exception("Calendar lookup failed")
        return json.dumps({"error": str(e), "events": []})
    return json.dumps({"date": date, "events": events})


def make_send_email_tool(thread_id: str | None) -> Callable:
    """Build a send_email tool bound to the current conversation thread.

    For the daily job (no thread yet), this opens a fresh thread.
    For replies, it threads the response into the existing Gmail thread.
    Outbound is hard-restricted to the configured recipient — the agent cannot
    redirect emails to anyone else.
    """

    @tool
    def send_email(subject: str, body: str) -> str:
        """Send an email to the user. `subject` is only used for new threads.

        Returns the Gmail thread_id of the sent message.
        """
        if thread_id:
            tid = reply_to(thread_id, body)
            return f"Reply sent on thread {tid}."
        tid = send_new(subject, body)
        return f"New email sent (thread {tid})."

    return send_email


def build_tools(thread_id: str | None) -> list:
    return [
        get_today,
        get_weather,
        get_calendar_events,
        make_send_email_tool(thread_id),
    ]
