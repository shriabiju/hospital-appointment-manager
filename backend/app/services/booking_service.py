"""
Core slot logic - the actual double-booking prevention + hold mechanism.
"""
from datetime import datetime, date, time, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.appointment import Appointment, AppointmentStatus
from app.models.doctor import DoctorProfile, DoctorLeave

_WEEKDAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def generate_available_slots(doctor: DoctorProfile, target_date: date, db: Session) -> list[datetime]:
    """
    working_hours + slot_duration minus existing held/confirmed appointments
    minus leave days for target_date.
    """
    is_on_leave = (
        db.query(DoctorLeave)
        .filter(DoctorLeave.doctor_id == doctor.id, DoctorLeave.leave_date == target_date)
        .first()
        is not None
    )
    if is_on_leave:
        return []

    weekday_key = _WEEKDAY_KEYS[target_date.weekday()]
    hours = doctor.working_hours.get(weekday_key)
    if not hours:
        return []

    start_str, end_str = hours
    start_h, start_m = map(int, start_str.split(":"))
    end_h, end_m = map(int, end_str.split(":"))
    day_start = datetime.combine(target_date, time(start_h, start_m))
    day_end = datetime.combine(target_date, time(end_h, end_m))
    duration = timedelta(minutes=doctor.slot_duration_minutes)

    all_slots = []
    cursor = day_start
    while cursor + duration <= day_end:
        all_slots.append(cursor)
        cursor += duration

    now = datetime.utcnow()
    taken = (
        db.query(Appointment.slot_start)
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.slot_start >= day_start,
            Appointment.slot_start < day_end,
            Appointment.status.in_([AppointmentStatus.held, AppointmentStatus.confirmed]),
        )
        .filter(
            (Appointment.status == AppointmentStatus.confirmed)
            | (Appointment.held_until > now)
        )
        .all()
    )
    taken_times = {t[0] for t in taken}

    return [s for s in all_slots if s not in taken_times]


def hold_slot(patient_id, doctor: DoctorProfile, slot_start: datetime, db: Session) -> Appointment:
    """
    Soft-locks a slot: inserts an appointment row with status=held,
    held_until=now()+SLOT_HOLD_MINUTES. Relies on the DB partial unique
    constraint (doctor_id, slot_start) WHERE status != 'cancelled' to
    reject a second concurrent hold/booking on the same slot.
    """
    target_date = slot_start.date()
    on_leave = (
        db.query(DoctorLeave)
        .filter(DoctorLeave.doctor_id == doctor.id, DoctorLeave.leave_date == target_date)
        .first()
    )
    if on_leave:
        raise ValueError("Doctor is on leave on this date")

    slot_end = slot_start + timedelta(minutes=doctor.slot_duration_minutes)
    held_until = datetime.utcnow() + timedelta(minutes=settings.slot_hold_minutes)

    appointment = Appointment(
        patient_id=patient_id,
        doctor_id=doctor.id,
        slot_start=slot_start,
        slot_end=slot_end,
        status=AppointmentStatus.held,
        held_until=held_until,
    )
    db.add(appointment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ValueError("This slot was just taken - please pick another")
    db.refresh(appointment)
    return appointment


def expire_stale_holds(db: Session) -> int:
    """
    Background job: releases holds past held_until by marking them
    cancelled (frees the slot back up via the partial unique index).
    Returns count of holds expired.
    """
    now = datetime.utcnow()
    stale = (
        db.query(Appointment)
        .filter(Appointment.status == AppointmentStatus.held, Appointment.held_until < now)
        .all()
    )
    for appt in stale:
        appt.status = AppointmentStatus.cancelled
    db.commit()
    return len(stale)


def confirm_booking(appointment_id, db: Session) -> Appointment:
    """
    held -> confirmed. Rejects if the hold already expired (patient took
    too long); expire_stale_holds should normally have already caught
    this, but this is the synchronous safety check at confirm time.
    Calendar + email side effects are triggered by the caller (route),
    once those services exist.
    """
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise ValueError("Appointment not found")
    if appointment.status != AppointmentStatus.held:
        raise ValueError(f"Cannot confirm appointment in status={appointment.status}")
    if appointment.held_until and appointment.held_until < datetime.utcnow():
        appointment.status = AppointmentStatus.cancelled
        db.commit()
        raise ValueError("Hold expired - please book again")

    appointment.status = AppointmentStatus.confirmed
    appointment.held_until = None
    db.commit()
    db.refresh(appointment)
    return appointment
