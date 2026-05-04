from __future__ import annotations

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from src.config import load_settings

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar.readonly",
]


def get_credentials() -> Credentials:
    settings = load_settings()
    creds: Credentials | None = None

    if settings.google_token_path.exists():
        creds = Credentials.from_authorized_user_file(
            str(settings.google_token_path), SCOPES
        )

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not settings.google_credentials_path.exists():
                raise FileNotFoundError(
                    f"Missing OAuth client secrets at {settings.google_credentials_path}. "
                    "Download from Google Cloud Console (OAuth client → Desktop app)."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(settings.google_credentials_path), SCOPES
            )
            creds = flow.run_local_server(port=0)

        settings.google_token_path.parent.mkdir(parents=True, exist_ok=True)
        settings.google_token_path.write_text(creds.to_json())

    return creds
