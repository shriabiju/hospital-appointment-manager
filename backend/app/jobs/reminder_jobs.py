"""
- schedule_reminders_for_prescription(appointment_id, prescription, db):
  called right after post-visit notes are saved; creates
  medication_reminders rows from prescription frequency/duration. Doses
  start the next day at 09:00 (predictable, avoids "reminder scheduled 5
  minutes in the past" edge cases from visit time), spaced evenly across
  the day based on parsed frequency.
- send_due_reminders(db): runs every N minutes (via scheduler.py), finds
  reminders with scheduled_time <= now and status=pending, logs a
  notification for email_service/retry_jobs to actually send, marks
  status=sent.
- recompute_adherence(patient_id, db): rolls up this patient's reminders
  from the trailing period into an adherence_scores row. Only reminders
  the patient has actually responded to (taken/missed) count toward the
  percentage - pending/sent-but-unanswered reminders are excluded rather
  than counted as missed, since "no response yet" isn't the same as
  "skipped it".
"""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.reminder import MedicationReminder, ReminderStatus
from app.models.adherence import AdherenceScore
from app.models.appointment import Appointment
from app.models.notification import NotificationLog, NotificationType, NotificationEvent, NotificationStatus

_FREQUENCY_TIMES_PER_DAY = {
    "once daily": 1, "1x daily": 1, "once a day": 1,
    "twice daily": 2, "2x daily": 2, "twice a day": 2,
    "thrice daily": 3, "3x daily": 3, "three times a day": 3,
    "4x daily": 4, "four times a day": 4,
}


def _parse_times_per_day(frequency: str) -> int:
    freq = frequency.strip().lower()
    for key, times in _FREQUENCY_TIMES_PER_DAY.items():
        if key in freq:
            return times
    # Unrecognized phrasing - default to once daily rather than guessing
    # aggressively; better to under-remind than spam based on a bad parse.
    return 1


def schedule_reminders_for_prescription(appointment_id, prescription: list[dict], db: Session) -> list[MedicationReminder]:
    start = (datetime.utcnow() + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    created = []

    for item in prescription:
        times_per_day = _parse_times_per_day(item["frequency"])
        duration_days = item["duration_days"]
        interval_hours = 24 / times_per_day

        for day in range(duration_days):
            for dose in range(times_per_day):
                scheduled_time = start + timedelta(days=day, hours=dose * interval_hours)
                reminder = MedicationReminder(
                    appointment_id=appointment_id,
                    drug_name=item["drug"],
                    scheduled_time=scheduled_time,
                    status=ReminderStatus.pending,
                )
                db.add(reminder)
                created.append(reminder)

    db.commit()
    return created


def send_due_reminders(db: Session) -> int:
    now = datetime.utcnow()
    due = (
        db.query(MedicationReminder)
        .filter(MedicationReminder.status == ReminderStatus.pending, MedicationReminder.scheduled_time <= now)
        .all()
    )

    for reminder in due:
        appointment = db.query(Appointment).filter(Appointment.id == reminder.appointment_id).first()
        db.add(
            NotificationLog(
                user_id=appointment.patient_id,
                type=NotificationType.email,
                event=NotificationEvent.reminder,
                status=NotificationStatus.retrying,
            )
        )
        reminder.status = ReminderStatus.sent

    db.commit()
    return len(due)


def recompute_adherence(patient_id, db: Session, trailing_days: int = 30) -> AdherenceScore | None:
    period_end = datetime.utcnow()
    period_start = period_end - timedelta(days=trailing_days)

    responded = (
        db.query(MedicationReminder)
        .join(Appointment, MedicationReminder.appointment_id == Appointment.id)
        .filter(
            Appointment.patient_id == patient_id,
            MedicationReminder.scheduled_time >= period_start,
            MedicationReminder.scheduled_time <= period_end,
            MedicationReminder.status.in_([ReminderStatus.taken, ReminderStatus.missed]),
        )
        .all()
    )

    if not responded:
        return None

    taken_count = sum(1 for r in responded if r.status == ReminderStatus.taken)
    adherence_pct = round((taken_count / len(responded)) * 100, 1)

    score = AdherenceScore(
        patient_id=patient_id,
        period_start=period_start,
        period_end=period_end,
        adherence_pct=adherence_pct,
    )
    db.add(score)
    db.commit()
    db.refresh(score)
    return score
