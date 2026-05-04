from __future__ import annotations

import argparse
import logging
import signal
import sys

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from src.config import load_settings
from src.jobs import run_daily_job, run_reply_poll
from src.observability import init_observability

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
log = logging.getLogger("weather-bro")


def run_scheduler() -> None:
    settings = load_settings()
    init_observability()

    scheduler = BlockingScheduler(timezone=settings.timezone)
    scheduler.add_job(
        run_daily_job,
        CronTrigger(hour=settings.daily_run_hour, minute=settings.daily_run_minute),
        id="daily_job",
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        run_reply_poll,
        IntervalTrigger(minutes=settings.email_poll_interval_minutes),
        id="reply_poll",
        max_instances=1,
        coalesce=True,
    )

    log.info(
        "Scheduler started — daily at %02d:%02d %s, replies every %d min",
        settings.daily_run_hour,
        settings.daily_run_minute,
        settings.timezone,
        settings.email_poll_interval_minutes,
    )

    def _shutdown(signum, _frame):  # noqa: ARG001
        log.info("Signal %d received, shutting down", signum)
        scheduler.shutdown(wait=False)
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)
    scheduler.start()


def main() -> None:
    parser = argparse.ArgumentParser(prog="weather-bro")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="Start scheduler (daily job + reply poller)")
    sub.add_parser("daily-now", help="Run the daily job once and exit")
    sub.add_parser("poll-now", help="Poll for replies once and exit")
    sub.add_parser("auth", help="Run Google OAuth flow and cache token")

    args = parser.parse_args()

    if args.cmd == "run":
        run_scheduler()
    elif args.cmd == "daily-now":
        run_daily_job()
    elif args.cmd == "poll-now":
        run_reply_poll()
    elif args.cmd == "auth":
        from src.google_auth import get_credentials

        get_credentials()
        log.info("Auth complete — token cached.")


if __name__ == "__main__":
    main()
