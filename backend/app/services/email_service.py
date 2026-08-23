"""
Wrapper around SendGrid. Templates are intentionally generic (event-level,
not populated with per-booking specifics) - notification_log only tracks
which event fired for which user, not the full context payload, so emails
point the user back into the app to see specifics rather than embedding
them. Never raises to the caller - failures are logged and left for
retry_jobs to pick back up.
"""
import logging

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.core.config import settings
from app.models.notification import NotificationEvent

logger = logging.getLogger(__name__)

_client: SendGridAPIClient | None = None

_EVENT_TEMPLATES: dict[NotificationEvent, tuple[str, str]] = {
    NotificationEvent.booking_confirm: (
        "Your appointment is confirmed",
        "Your appointment has been confirmed. Log in to the patient portal for details.",
    ),
    NotificationEvent.reminder: (
        "Medication reminder",
        "It's time for one of your scheduled medications. Log in to mark it as taken.",
    ),
    NotificationEvent.cancellation: (
        "Appointment cancelled",
        "Your appointment has been cancelled. Log in to the patient portal to rebook.",
    ),
    NotificationEvent.leave_conflict: (
        "Your appointment needs to be rescheduled",
        "Your doctor is unavailable on the scheduled date and your appointment was cancelled. "
        "Log in to the patient portal to book a new slot.",
    ),
    NotificationEvent.triage_alert: (
        "Urgent: a patient needs your attention",
        "One of your patients' symptoms were flagged as high urgency. "
        "Log in to the doctor portal to review.",
    ),
}


def _get_client() -> SendGridAPIClient:
    global _client
    if _client is None:
        _client = SendGridAPIClient(settings.sendgrid_api_key)
    return _client


def send_notification_email(to_email: str, event: NotificationEvent) -> bool:
    subject, body = _EVENT_TEMPLATES.get(
        event, ("Notification from your clinic", "You have a new notification. Please check the app.")
    )

    message = Mail(
        from_email=settings.sendgrid_from_email,
        to_emails=to_email,
        subject=subject,
        plain_text_content=body,
    )

    try:
        client = _get_client()
        response = client.send(message)
        return 200 <= response.status_code < 300
    except Exception:
        logger.exception("SendGrid send failed for event=%s to=%s", event, to_email)
        return False
