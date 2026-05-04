from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage

from src.agent import build_daily_agent, build_reply_agent
from src.config import load_settings
from src.gmail_client import fetch_unread_replies, get_thread_text, mark_read
from src.observability import init_observability

log = logging.getLogger(__name__)


def run_daily_job() -> None:
    """Trigger the morning clothing recommendation."""
    init_observability()
    log.info("Running daily job")

    agent = build_daily_agent()
    result = agent.invoke(
        {
            "messages": [
                HumanMessage(
                    content="Run your daily routine: check date, weather, and calendar, "
                    "then send today's outfit recommendation."
                )
            ]
        }
    )
    final = result["messages"][-1]
    log.info("Daily job complete. Final agent message: %s", final.content[:200])


def run_reply_poll() -> None:
    """Poll inbox for unread allowlisted replies and respond to each."""
    init_observability()
    settings = load_settings()
    allowlist = [settings.recipient_email]
    inbound = fetch_unread_replies(allowlist)
    if not inbound:
        log.debug("No new replies")
        return

    log.info("Processing %d new reply/replies", len(inbound))
    for msg in inbound:
        try:
            history = get_thread_text(msg.thread_id)
            agent = build_reply_agent(thread_id=msg.thread_id, thread_history=history)
            agent.invoke(
                {
                    "messages": [
                        HumanMessage(
                            content=f"User just replied with:\n\n{msg.body}\n\n"
                            "Answer their question and send the reply."
                        )
                    ]
                }
            )
            mark_read(msg.message_id)
            log.info("Replied to thread %s", msg.thread_id)
        except Exception:  # noqa: BLE001
            log.exception("Failed handling message %s; leaving unread for retry", msg.message_id)
