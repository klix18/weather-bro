from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Iterable

from googleapiclient.discovery import build

from src.config import load_settings
from src.google_auth import get_credentials

log = logging.getLogger(__name__)


@dataclass
class InboundMessage:
    message_id: str
    thread_id: str
    from_addr: str
    subject: str
    body: str
    snippet: str


def _service():
    return build("gmail", "v1", credentials=get_credentials(), cache_discovery=False)


def send_new(subject: str, body: str) -> str:
    """Send a fresh email. Returns the Gmail thread_id."""
    settings = load_settings()
    msg = EmailMessage()
    msg["To"] = settings.recipient_email
    msg["From"] = settings.sender_email
    msg["Subject"] = subject
    msg.set_content(body)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    sent = _service().users().messages().send(userId="me", body={"raw": raw}).execute()
    return sent["threadId"]


def reply_to(thread_id: str, body: str) -> str:
    """Reply within an existing Gmail thread. Subject is inherited."""
    settings = load_settings()
    svc = _service()
    thread = svc.users().threads().get(userId="me", id=thread_id, format="metadata",
                                       metadataHeaders=["Subject", "Message-ID", "References"]).execute()
    last = thread["messages"][-1]
    headers = {h["name"]: h["value"] for h in last["payload"]["headers"]}

    subject = headers.get("Subject", "")
    if not subject.lower().startswith("re:"):
        subject = "Re: " + subject

    msg = EmailMessage()
    msg["To"] = settings.recipient_email
    msg["From"] = settings.sender_email
    msg["Subject"] = subject
    if "Message-ID" in headers:
        msg["In-Reply-To"] = headers["Message-ID"]
        prior_refs = headers.get("References", "")
        msg["References"] = (prior_refs + " " + headers["Message-ID"]).strip()
    msg.set_content(body)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    sent = svc.users().messages().send(
        userId="me", body={"raw": raw, "threadId": thread_id}
    ).execute()
    return sent["threadId"]


def _decode_part(part: dict) -> str:
    data = part.get("body", {}).get("data")
    if not data:
        return ""
    return base64.urlsafe_b64decode(data.encode()).decode("utf-8", errors="replace")


def _extract_body(payload: dict) -> str:
    if payload.get("mimeType", "").startswith("text/plain"):
        return _decode_part(payload)
    parts = payload.get("parts") or []
    for p in parts:
        if p.get("mimeType") == "text/plain":
            text = _decode_part(p)
            if text:
                return text
    for p in parts:
        text = _extract_body(p)
        if text:
            return text
    return ""


def fetch_unread_replies(allowlisted_senders: Iterable[str]) -> list[InboundMessage]:
    """Pull unread inbox messages from allowlisted senders. Returns parsed messages."""
    svc = _service()
    sender_filter = " OR ".join(f"from:{s}" for s in allowlisted_senders)
    query = f"is:unread in:inbox ({sender_filter})"
    listing = svc.users().messages().list(userId="me", q=query, maxResults=20).execute()
    ids = [m["id"] for m in listing.get("messages", [])]

    out: list[InboundMessage] = []
    for mid in ids:
        msg = svc.users().messages().get(userId="me", id=mid, format="full").execute()
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        from_addr = headers.get("From", "")

        if not any(s.lower() in from_addr.lower() for s in allowlisted_senders):
            log.warning("Skipping message %s — sender %r not in allowlist", mid, from_addr)
            continue

        out.append(
            InboundMessage(
                message_id=mid,
                thread_id=msg["threadId"],
                from_addr=from_addr,
                subject=headers.get("Subject", ""),
                body=_extract_body(msg["payload"]),
                snippet=msg.get("snippet", ""),
            )
        )
    return out


def mark_read(message_id: str) -> None:
    _service().users().messages().modify(
        userId="me", id=message_id, body={"removeLabelIds": ["UNREAD"]}
    ).execute()


def get_thread_text(thread_id: str) -> str:
    """Format an entire Gmail thread as plain text for seeding the reply agent."""
    thread = _service().users().threads().get(userId="me", id=thread_id, format="full").execute()
    out = []
    for msg in thread.get("messages", []):
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        sender = headers.get("From", "")
        date = headers.get("Date", "")
        subject = headers.get("Subject", "")
        body = _extract_body(msg["payload"]).strip()
        out.append(f"--- From: {sender} | Date: {date} | Subject: {subject} ---\n{body}")
    return "\n\n".join(out)
