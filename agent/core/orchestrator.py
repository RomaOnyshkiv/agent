"""Orchestrator — wires the scheduler and bot together.

Running modes:
  python -m agent            → starts scheduler + Telegram bot
  python -m agent mail       → run mail summary once and print
  python -m agent cv "<jd>"  → run CV builder once
  python -m agent search "<query>" → search Drive once
  python -m agent auth       → run OAuth flows for Gmail + Drive
"""

import sys

from apscheduler.schedulers.background import BackgroundScheduler

from agent.config.config_reader import ConfigReader
from agent.core.telegram_bot import run_bot
from agent.tasks.cv_builder import CVBuilderTask
from agent.tasks.drive_search import DriveSearchTask
from agent.tasks.mail_summary import MailSummaryTask
from agent.utils.logger import get_logger

logger = get_logger(__name__)


class Orchestrator:

    def __init__(self) -> None:
        self._scheduler = BackgroundScheduler()

    def start(self) -> None:
        self._register_scheduled_jobs()
        self._scheduler.start()
        logger.info("Scheduler started")
        run_bot()

    def _register_scheduled_jobs(self) -> None:
        hour = int(ConfigReader.get_or_default("mail_schedule_hour", "8"))
        minute = int(ConfigReader.get_or_default("mail_schedule_minute", "0"))

        self._scheduler.add_job(
            self._scheduled_mail_summary,
            trigger="cron",
            hour=hour,
            minute=minute,
            id="mail_summary",
        )
        logger.info("Mail summary scheduled at %02d:%02d", hour, minute)

    def _scheduled_mail_summary(self) -> None:
        logger.info("Running scheduled mail summary")
        try:
            summary = MailSummaryTask().run()
            logger.info("Scheduled mail summary done (%d chars)", len(summary))
            # TODO: push to Telegram via bot.send_message(CHAT_ID, summary)
        except Exception:
            logger.exception("Scheduled mail summary failed")



def _run_mail_once() -> None:
    print(MailSummaryTask().run())


def _run_cv_once(jd: str) -> None:
    task = CVBuilderTask()
    analysis, path = task.run(jd)
    print(f"CV written to: {path}")
    print(f"\nRole: {analysis.role_summary}")
    print(f"Keywords: {', '.join(analysis.keywords)}")


def _run_search_once(query: str) -> None:
    results = DriveSearchTask().run(query)
    if not results:
        print("No files found.")
        return
    for f in results:
        print(f"  {f.name}  ({f.mime_type})  modified: {f.modified_time[:10]}")


def _run_auth() -> None:
    from agent.tools.auth_manager import AuthManager
    from agent.config.config_reader import ConfigReader
    print("Running OAuth for Gmail…")
    AuthManager.get_credentials("gmail", [ConfigReader.get("gmail_scopes")])
    print("Gmail auth complete.")
    print("Running OAuth for Drive…")
    AuthManager.get_credentials("drive", [ConfigReader.get("drive_scopes")])
    print("Drive auth complete.")


def main() -> None:
    args = sys.argv[1:]

    if not args:
        Orchestrator().start()
        return

    command = args[0].lower()

    if command == "mail":
        _run_mail_once()
    elif command == "cv":
        jd = " ".join(args[1:])
        if not jd:
            print("Usage: python -m agent cv '<job description>'")
            sys.exit(1)
        _run_cv_once(jd)
    elif command == "search":
        query = " ".join(args[1:])
        if not query:
            print("Usage: python -m agent search '<query>'")
            sys.exit(1)
        _run_search_once(query)
    elif command == "auth":
        _run_auth()
    else:
        print(f"Unknown command: {command}")
        print("Usage: python -m agent [mail|cv|search|auth]")
        sys.exit(1)
