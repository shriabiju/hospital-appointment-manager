"""
GET /api/calendar/oauth/start     - returns a Google consent URL for the
                                     current user; frontend redirects the
                                     browser to it. The user's id is passed
                                     as the OAuth `state` param so the
                                     callback (no auth header available on
                                     a browser redirect) knows who to
                                     attach the resulting refresh token to.
GET /api/calendar/oauth/callback  - Google redirects here with `code` and
                                     `state` after consent; exchanges the
                                     code for tokens and stores them.

create/update/delete_event calls are made internally by
appointments.py/leave_conflict_job on the booking lifecycle - not exposed
as direct endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services.calendar_service import _build_flow, exchange_code_for_tokens

router = APIRouter()


@router.get("/oauth/start")
def oauth_start(current_user: User = Depends(get_current_user)):
    flow = _build_flow()
    auth_url, _ = flow.authorization_url(
        access_type="offline", prompt="consent", state=str(current_user.id)
    )
    return {"authorization_url": auth_url}


@router.get("/oauth/callback")
def oauth_callback(code: str = Query(...), state: str = Query(...), db: Session = Depends(get_db)):
    success = exchange_code_for_tokens(code, state, db)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to connect Google Calendar")
    return {"connected": True}
