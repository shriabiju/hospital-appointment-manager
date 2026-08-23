"""
GET  /api/appointments                                    - the current
                                                              user's own
                                                              appointments
                                                              (patient or
                                                              doctor scoped
                                                              by role),
                                                              optional
                                                              ?status=
                                                              filter
GET  /api/appointments/available-slots?doctor_id=&date=  - available slots
POST /api/appointments/hold                               - soft-lock a slot
POST /api/appointments/{id}/symptoms                      - submit symptom
                                                              form -> LLM
                                                              pre-visit
                                                              summary
                                                              (RAG-enriched)
                                                              -> triage check
POST /api/appointments/{id}/confirm                       - confirm booking
                                                              -> creates
                                                              Google Calendar
                                                              events for
                                                              patient + doctor
                                                              -> logs booking
                                                              confirmation
                                                              notifications
POST /api/appointments/{id}/cancel                        - cancel a
                                                              held/confirmed
                                                              appointment ->
                                                              deletes calendar
                                                              events -> logs
                                                              cancellation
                                                              notifications
"""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_role, get_current_user
from app.models.user import User, UserRole
from app.models.doctor import DoctorProfile
from app.models.appointment import Appointment, AppointmentStatus, UrgencyLevel
from app.models.symptom import SymptomForm, PreVisitSummary, LLMStatus
from app.models.notification import (
    CalendarEvent,
    NotificationLog,
    NotificationType,
    NotificationEvent,
    NotificationStatus,
)
from app.schemas.appointment import (
    SlotHoldRequest,
    AppointmentOut,
    AvailableSlotsResponse,
    AppointmentListItemOut,
)
from app.schemas.symptom import SymptomFormCreate, PreVisitSummaryOut
from app.services.booking_service import generate_available_slots, hold_slot, confirm_booking
from app.services.llm_service import generate_pre_visit_summary
from app.services.rag_service import retrieve_relevant_history
from app.services.triage_service import on_urgency_determined
from app.services.calendar_service import create_event, delete_event

router = APIRouter()


@router.get("", response_model=list[AppointmentListItemOut])
def list_my_appointments(
    status_filter: AppointmentStatus | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
        )
    )

    if current_user.role == UserRole.patient:
        query = query.filter(Appointment.patient_id == current_user.id)
    elif current_user.role == UserRole.doctor:
        profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
        if not profile:
            return []
        query = query.filter(Appointment.doctor_id == profile.id)
    else:
        raise HTTPException(status_code=403, detail="Admins do not have a personal appointment list")

    if status_filter:
        query = query.filter(Appointment.status == status_filter)

    appointments = query.order_by(Appointment.slot_start.desc()).all()

    return [
        AppointmentListItemOut(
            id=a.id,
            doctor_id=a.doctor_id,
            patient_id=a.patient_id,
            doctor_name=a.doctor.user.name,
            patient_name=a.patient.name,
            specialisation=a.doctor.specialisation,
            slot_start=a.slot_start,
            slot_end=a.slot_end,
            status=a.status,
            urgency_level=a.urgency_level,
        )
        for a in appointments
    ]


@router.get("/available-slots", response_model=AvailableSlotsResponse)
def available_slots(
    doctor_id: str,
    date: date,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    slots = generate_available_slots(doctor, date, db)
    return AvailableSlotsResponse(doctor_id=doctor.id, date=date, slots=slots)


@router.post("/hold", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def hold(
    payload: SlotHoldRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.patient)),
):
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == payload.doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    try:
        appointment = hold_slot(current_user.id, doctor, payload.slot_start, db)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return appointment


@router.post("/{appointment_id}/symptoms", response_model=PreVisitSummaryOut)
def submit_symptoms(
    appointment_id: str,
    payload: SymptomFormCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.patient)),
):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your appointment")
    if appointment.status != AppointmentStatus.held:
        raise HTTPException(
            status_code=409,
            detail="Symptoms can only be submitted while the hold is active, before confirming",
        )

    existing = db.query(SymptomForm).filter(SymptomForm.appointment_id == appointment.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Symptom form already submitted for this appointment")

    db.add(SymptomForm(appointment_id=appointment.id, raw_symptoms=payload.raw_symptoms))
    db.commit()

    # RAG: pull relevant history for this patient, if any (None is fine -
    # the LLM call just proceeds without extra context).
    history_context = retrieve_relevant_history(current_user.id, payload.raw_symptoms, db)

    llm_result = generate_pre_visit_summary(payload.raw_symptoms, history_context)

    if llm_result["status"] == "success":
        summary = PreVisitSummary(
            appointment_id=appointment.id,
            urgency_level=UrgencyLevel(llm_result["urgency_level"]),
            chief_complaint=llm_result.get("chief_complaint"),
            suggested_questions=llm_result.get("suggested_questions"),
            llm_status=LLMStatus.success,
        )
        appointment.urgency_level = summary.urgency_level
    else:
        # Graceful failure: booking flow is never blocked by an LLM outage.
        # llm_status=pending_retry lets the background retry job pick this
        # back up later.
        summary = PreVisitSummary(appointment_id=appointment.id, llm_status=LLMStatus.pending_retry)

    db.add(summary)
    db.commit()
    db.refresh(summary)
    db.refresh(appointment)

    triage_result = {"triage_triggered": False, "earlier_slot": None}
    if summary.urgency_level == UrgencyLevel.high:
        triage_result = on_urgency_determined(appointment, db)

    return PreVisitSummaryOut(
        appointment_id=appointment.id,
        urgency_level=summary.urgency_level,
        chief_complaint=summary.chief_complaint,
        suggested_questions=summary.suggested_questions,
        llm_status=summary.llm_status,
        triage_triggered=triage_result["triage_triggered"],
        earlier_slot_suggestion=triage_result["earlier_slot"],
    )


@router.post("/{appointment_id}/confirm", response_model=AppointmentOut)
def confirm(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.patient)),
):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your appointment")

    try:
        appointment = confirm_booking(appointment_id, db)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == appointment.doctor_id).first()

    # Calendar sync: best-effort for each side independently - a patient
    # who hasn't connected their calendar shouldn't block the doctor's
    # event (and vice versa). create_event returns None on any failure,
    # including "not connected", so this never raises.
    patient_event_id = create_event(
        appointment.patient_id,
        f"Appointment with Dr. {doctor.user.name}",
        "Booked via Healthcare Appointment Manager",
        appointment.slot_start,
        appointment.slot_end,
        db,
    )
    doctor_event_id = create_event(
        doctor.user_id,
        f"Appointment with {current_user.name}",
        "Booked via Healthcare Appointment Manager",
        appointment.slot_start,
        appointment.slot_end,
        db,
    )
    if patient_event_id or doctor_event_id:
        db.add(CalendarEvent(
            appointment_id=appointment.id,
            patient_calendar_event_id=patient_event_id,
            doctor_calendar_event_id=doctor_event_id,
        ))

    db.add(NotificationLog(
        user_id=appointment.patient_id, type=NotificationType.email,
        event=NotificationEvent.booking_confirm, status=NotificationStatus.retrying,
    ))
    db.add(NotificationLog(
        user_id=doctor.user_id, type=NotificationType.email,
        event=NotificationEvent.booking_confirm, status=NotificationStatus.retrying,
    ))
    db.commit()
    db.refresh(appointment)
    return appointment


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.patient)),
):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your appointment")
    if appointment.status not in (AppointmentStatus.held, AppointmentStatus.confirmed):
        raise HTTPException(status_code=409, detail=f"Cannot cancel appointment in status={appointment.status}")

    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == appointment.doctor_id).first()
    calendar_event = db.query(CalendarEvent).filter(CalendarEvent.appointment_id == appointment.id).first()

    if calendar_event:
        if calendar_event.patient_calendar_event_id:
            delete_event(appointment.patient_id, calendar_event.patient_calendar_event_id, db)
        if calendar_event.doctor_calendar_event_id:
            delete_event(doctor.user_id, calendar_event.doctor_calendar_event_id, db)

    appointment.status = AppointmentStatus.cancelled

    db.add(NotificationLog(
        user_id=appointment.patient_id, type=NotificationType.email,
        event=NotificationEvent.cancellation, status=NotificationStatus.retrying,
    ))
    db.add(NotificationLog(
        user_id=doctor.user_id, type=NotificationType.email,
        event=NotificationEvent.cancellation, status=NotificationStatus.retrying,
    ))
    db.commit()
    db.refresh(appointment)
    return appointment
