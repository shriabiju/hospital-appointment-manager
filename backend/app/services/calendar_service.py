"""
Wrapper around Google Calendar API (OAuth2). Every function follows the
same graceful-failure contract as email_service/llm_service: calendar
sync is a nice-to-have layered on top of a booking that already exists in
the DB - it never raises past the caller, and failures are logged for a
human to notice rather than blocking the booking flow.

OAuth flow (handled by app.api.routes.calendar):
1. get_authorization_url() -> user consents in browser
2. exchange_code_for_tokens(code, user_id, db) -> stores refresh_token in
   google_credentials
3. create_event/update_event/delete_event use the stored refresh_token to
   get a fresh access_token via google-auth, then call the Calendar API
"""
import logging
from datetime import datetime

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.google_credential import GoogleCredential
from app.models.notification import CalendarEvent

logger = logging.getLogger(__name__)

_SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def _build_flow() -> Flow:
    client_config = {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_redirect_uri],
        }
    }
    return Flow.from_client_config(client_config, scopes=_SCOPES, redirect_uri=settings.google_redirect_uri)


def get_authorization_url() -> str:
    flow = _build_flow()
    auth_url, _ = flow.authorization_url(access_type="offline", prompt="consent")
    return auth_url


def exchange_code_for_tokens(code: str, user_id, db: Session) -> bool:
    try:
        flow = _build_flow()
        flow.fetch_token(code=code)
        creds = flow.credentials
    except Exception:
        logger.exception("Failed to exchange OAuth code for user %s", user_id)
        return False

    existing = db.query(GoogleCredential).filter(GoogleCredential.user_id == user_id).first()
    if existing:
        existing.refresh_token = creds.refresh_token or existing.refresh_token
        existing.access_token = creds.token
        existing.token_expiry = creds.expiry
    else:
        db.add(GoogleCredential(
            user_id=user_id,
            refresh_token=creds.refresh_token,
            access_token=creds.token,
            token_expiry=creds.expiry,
        ))
    db.commit()
    return True


def _get_calendar_client(user_id, db: Session):
    cred_row = db.query(GoogleCredential).filter(GoogleCredential.user_id == user_id).first()
    if not cred_row:
        return None

    creds = Credentials(
        token=cred_row.access_token,
        refresh_token=cred_row.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=_SCOPES,
    )
    return build("calendar", "v3", credentials=creds)


def _event_body(summary: str, description: str, start: datetime, end: datetime) -> dict:
    return {
        "summary": summary,
        "description": description,
        "start": {"dateTime": start.isoformat(), "timeZone": "UTC"},
        "end": {"dateTime": end.isoformat(), "timeZone": "UTC"},
    }


def create_event(user_id, summary: str, description: str, start: datetime, end: datetime, db: Session) -> str | None:
    """Returns the Google event id on success, None on any failure (user
    hasn't connected their calendar, API error, etc.)."""
    client = _get_calendar_client(user_id, db)
    if client is None:
        return None

    try:
        event = client.events().insert(
            calendarId="primary", body=_event_body(summary, description, start, end)
        ).execute()
        return event.get("id")
    except Exception:
        logger.exception("Failed to create calendar event for user %s", user_id)
        return None


def update_event(user_id, event_id: str, summary: str, description: str, start: datetime, end: datetime, db: Session) -> bool:
    client = _get_calendar_client(user_id, db)
    if client is None:
        return False

    try:
        client.events().update(
            calendarId="primary", eventId=event_id, body=_event_body(summary, description, start, end)
        ).execute()
        return True
    except Exception:
        logger.exception("Failed to update calendar event %s for user %s", event_id, user_id)
        return False


def delete_event(user_id, event_id: str, db: Session) -> bool:
    client = _get_calendar_client(user_id, db)
    if client is None:
        return False

    try:
        client.events().delete(calendarId="primary", eventId=event_id).execute()
        return True
    except Exception:
        logger.exception("Failed to delete calendar event %s for user %s", event_id, user_id)
        return False
