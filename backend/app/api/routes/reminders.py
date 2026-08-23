"""
GET  /api/reminders                - patient's own reminders (upcoming/past)
POST /api/reminders/{id}/respond   - mark taken/missed -> rolls into
                                      adherence_scores (the adherence loop
                                      standout feature)
"""
from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models.user import User, UserRole
from app.models.reminder import MedicationReminder, ReminderStatus
from app.models.appointment import Appointment
from app.schemas.reminder import ReminderOut, ReminderResponseRequest, AdherenceOut
from app.jobs.reminder_jobs import recompute_adherence

router = APIRouter()


@router.get("", response_model=list[ReminderOut])
def list_my_reminders(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.patient)),
):
    return (
        db.query(MedicationReminder)
        .join(Appointment, MedicationReminder.appointment_id == Appointment.id)
        .filter(Appointment.patient_id == current_user.id)
        .order_by(MedicationReminder.scheduled_time)
        .all()
    )


@router.post("/{reminder_id}/respond", response_model=ReminderOut)
def respond_to_reminder(
    reminder_id: str,
    payload: ReminderResponseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.patient)),
):
    reminder = (
        db.query(MedicationReminder)
        .join(Appointment, MedicationReminder.appointment_id == Appointment.id)
        .filter(MedicationReminder.id == reminder_id, Appointment.patient_id == current_user.id)
        .first()
    )
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")

    reminder.status = ReminderStatus.taken if payload.taken else ReminderStatus.missed
    db.commit()
    db.refresh(reminder)

    # Feeds forward into the next visit's RAG context via adherence_scores.
    recompute_adherence(current_user.id, db)

    return reminder


@router.get("/adherence", response_model=AdherenceOut)
def my_adherence(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.patient)),
):
    from app.models.adherence import AdherenceScore

    latest = (
        db.query(AdherenceScore)
        .filter(AdherenceScore.patient_id == current_user.id)
        .order_by(AdherenceScore.updated_at.desc())
        .first()
    )
    if not latest:
        raise HTTPException(status_code=404, detail="No adherence data yet")
    return latest
