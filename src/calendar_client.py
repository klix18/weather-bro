from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from googleapiclient.discovery import build

from src.config import load_settings
from src.google_auth import get_credentials


def _service():
    return build("calendar", "v3", credentials=get_credentials(), cache_discovery=False)


def list_events_for_date(date_iso: str) -> list[dict]:
    """List events for a single day (ISO date, e.g. '2026-05-03') in the user's timezone."""
    settings = load_settings()
    tz = ZoneInfo(settings.timezone)
    day = datetime.fromisoformat(date_iso).replace(tzinfo=tz)
    start = day.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)

    resp = (
        _service()
        .events()
        .list(
            calendarId="primary",
            timeMin=start.isoformat(),
            timeMax=end.isoformat(),
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    out = []
    for ev in resp.get("items", []):
        start_dt = ev["start"].get("dateTime") or ev["start"].get("date")
        end_dt = ev["end"].get("dateTime") or ev["end"].get("date")
        out.append(
            {
                "summary": ev.get("summary", ""),
                "start": start_dt,
                "end": end_dt,
                "location": ev.get("location", ""),
                "description": ev.get("description", ""),
            }
        )
    return out
