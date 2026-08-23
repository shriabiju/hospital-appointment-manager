"""
handle_doctor_leave(doctor_id, leave_date, db): called synchronously right
after admin marks a leave day. Finds all confirmed appointments for that
doctor on that date, cancels each, and writes a notification_log row per
affected patient (status=retrying) so the retry job / email_service can
pick it up and actually send the cancellation email once that layer exists.
Calendar-event deletion is added once calendar_service exists - deferred
here the same way.
"""
from datetime import datetime, time

from sqlalchemy.orm import Session

from app.models.appointment import Appointment, AppointmentStatus
from app.models.notification import NotificationLog, NotificationType, NotificationEvent, NotificationStatus


def handle_doctor_leave(doctor_id, leave_date, db: Session) -> list[Appointment]:
    day_start = datetime.combine(leave_date, time.min)
    day_end = datetime.combine(leave_date, time.max)

    affected = (
        db.query(Appointment)
        .filter(
            Appointment.doctor_id == doctor_id,
            Appointment.slot_start >= day_start,
            Appointment.slot_start <= day_end,
            Appointment.status == AppointmentStatus.confirmed,
        )
        .all()
    )

    for appt in affected:
        appt.status = AppointmentStatus.cancelled
        db.add(
            NotificationLog(
                user_id=appt.patient_id,
                type=NotificationType.email,
                event=NotificationEvent.leave_conflict,
                status=NotificationStatus.retrying,
            )
        )

    db.commit()
    return affected
