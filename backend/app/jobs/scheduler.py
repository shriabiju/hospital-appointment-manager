"""
APScheduler instance (BackgroundScheduler), started from app.main on
startup. In-process, no Redis/Celery worker needed - single deploy target
works fine on free hosting.

Jobs registered:
- expire_stale_holds: every 1 minute (frees slots whose hold expired
  before the patient confirmed)
- send_due_reminders: every 5 minutes (dispatches medication reminders
  that have come due)
- retry_failed_notifications: every 5 minutes (actually sends emails for
  notification_log rows stuck in status=retrying)
- retry_failed_llm_calls: every 10 minutes (re-attempts LLM calls that
  failed the first time, so a Groq outage is self-healing rather than
  leaving summaries permanently blank)
"""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.database import SessionLocal
from app.services.booking_service import expire_stale_holds
from app.jobs.reminder_jobs import send_due_reminders
from app.jobs.retry_jobs import retry_failed_notifications, retry_failed_llm_calls

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def _run_expire_stale_holds():
    db = SessionLocal()
    try:
        count = expire_stale_holds(db)
        if count:
            logger.info("Expired %d stale slot holds", count)
    finally:
        db.close()


def _run_send_due_reminders():
    db = SessionLocal()
    try:
        count = send_due_reminders(db)
        if count:
            logger.info("Dispatched %d due medication reminders", count)
    finally:
        db.close()


def _run_retry_failed_notifications():
    db = SessionLocal()
    try:
        count = retry_failed_notifications(db)
        if count:
            logger.info("Successfully retried %d notifications", count)
    finally:
        db.close()


def _run_retry_failed_llm_calls():
    db = SessionLocal()
    try:
        result = retry_failed_llm_calls(db)
        if result["pre_visit_retried"] or result["post_visit_retried"]:
            logger.info("Retried LLM calls: %s", result)
    finally:
        db.close()


scheduler.add_job(_run_expire_stale_holds, "interval", minutes=1, id="expire_stale_holds")
scheduler.add_job(_run_send_due_reminders, "interval", minutes=5, id="send_due_reminders")
scheduler.add_job(_run_retry_failed_notifications, "interval", minutes=5, id="retry_failed_notifications")
scheduler.add_job(_run_retry_failed_llm_calls, "interval", minutes=10, id="retry_failed_llm_calls")
