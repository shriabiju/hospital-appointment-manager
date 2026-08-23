"""
Urgency-driven smart triage (the standout feature that makes the AI's
output change system behavior, not just get displayed).
"""
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.appointment import Appointment, UrgencyLevel
from app.models.doctor import DoctorProfile
from app.models.notification import NotificationLog, NotificationType, NotificationEvent, NotificationStatus
from app.services.booking_service import generate_available_slots


def on_urgency_determined(appointment: Appointment, db: Session) -> dict:
    """
    Called right after pre_visit_summary.urgency_level is set. If urgency
    is High and the feature flag is on:
      - checks for an earlier available slot with the same doctor
      - does NOT auto-move the booking (that's the patient's call) -
        returns the suggestion so the route can surface it to them
      - always logs an immediate doctor notification, rather than the
        doctor finding out only via the scheduled pre-visit reminder

    Returns {"triage_triggered": bool, "earlier_slot": datetime | None}
    """
    if appointment.urgency_level != UrgencyLevel.high or not settings.high_urgency_auto_reschedule:
        return {"triage_triggered": False, "earlier_slot": None}

    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == appointment.doctor_id).first()

    earlier_slot = None
    same_day_slots = generate_available_slots(doctor, appointment.slot_start.date(), db)
    earlier_candidates = [s for s in same_day_slots if s < appointment.slot_start]
    if earlier_candidates:
        earlier_slot = min(earlier_candidates)

    db.add(
        NotificationLog(
            user_id=doctor.user_id,
            type=NotificationType.email,
            event=NotificationEvent.triage_alert,
            status=NotificationStatus.retrying,
        )
    )
    db.commit()

    return {"triage_triggered": True, "earlier_slot": earlier_slot}
