"""
Doctor-only:
POST /api/visits/{appointment_id}/notes           - submit doctor_notes +
                                                      prescription -> LLM
                                                      post-visit summary ->
                                                      stored as a visit
                                                      embedding for future
                                                      RAG retrieval ->
                                                      medication reminders
                                                      scheduled ->
                                                      appointment marked
                                                      completed
POST /api/visits/{appointment_id}/confirm-urgency  - doctor agrees/overrides
                                                      the AI's predicted
                                                      urgency (the
                                                      calibration/
                                                      accountability loop)

Patient-only:
GET  /api/visits/{appointment_id}/summary          - the patient-friendly
                                                      post-visit summary,
                                                      once the doctor has
                                                      submitted notes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models.user import User, UserRole
from app.models.doctor import DoctorProfile
from app.models.appointment import Appointment, AppointmentStatus
from app.models.symptom import PreVisitSummary, LLMStatus
from app.models.post_visit import PostVisitNote, PatientSummary
from app.models.calibration import UrgencyCalibration
from app.schemas.symptom import PreVisitSummaryOut
from app.schemas.post_visit import (
    PostVisitNotesCreate,
    PatientSummaryOut,
    UrgencyConfirmRequest,
    UrgencyConfirmOut,
)
from app.services.llm_service import generate_post_visit_summary
from app.services.rag_service import embed_and_store
from app.jobs.reminder_jobs import schedule_reminders_for_prescription

router = APIRouter()


def _get_owned_appointment(appointment_id: str, current_user: User, db: Session) -> Appointment:
    profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=403, detail="No doctor profile for this account")

    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.doctor_id != profile.id:
        raise HTTPException(status_code=403, detail="Not your appointment")
    return appointment


@router.get("/{appointment_id}/pre-visit-summary", response_model=PreVisitSummaryOut)
def get_pre_visit_summary(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.doctor)),
):
    appointment = _get_owned_appointment(appointment_id, current_user, db)

    pre_visit = db.query(PreVisitSummary).filter(PreVisitSummary.appointment_id == appointment.id).first()
    if not pre_visit:
        raise HTTPException(status_code=404, detail="No symptom form submitted for this appointment yet")

    return PreVisitSummaryOut(
        appointment_id=appointment.id,
        urgency_level=pre_visit.urgency_level,
        chief_complaint=pre_visit.chief_complaint,
        suggested_questions=pre_visit.suggested_questions,
        llm_status=pre_visit.llm_status,
    )


@router.post("/{appointment_id}/notes", response_model=PatientSummaryOut, status_code=status.HTTP_201_CREATED)
def submit_post_visit_notes(
    appointment_id: str,
    payload: PostVisitNotesCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.doctor)),
):
    appointment = _get_owned_appointment(appointment_id, current_user, db)
    if appointment.status != AppointmentStatus.confirmed:
        raise HTTPException(status_code=409, detail="Notes can only be submitted for a confirmed appointment")

    existing = db.query(PostVisitNote).filter(PostVisitNote.appointment_id == appointment.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Post-visit notes already submitted for this appointment")

    prescription_dicts = [item.model_dump() for item in payload.prescription]
    db.add(PostVisitNote(
        appointment_id=appointment.id,
        doctor_notes=payload.doctor_notes,
        prescription=prescription_dicts,
    ))
    db.commit()

    llm_result = generate_post_visit_summary(payload.doctor_notes, prescription_dicts)

    if llm_result["status"] == "success":
        summary = PatientSummary(
            appointment_id=appointment.id,
            summary_text=llm_result.get("summary_text"),
            medication_schedule=llm_result.get("medication_schedule"),
            llm_status=LLMStatus.success,
        )
    else:
        # Graceful failure: the visit record is already saved regardless;
        # a retry job picks this back up later.
        summary = PatientSummary(appointment_id=appointment.id, llm_status=LLMStatus.pending_retry)

    db.add(summary)
    appointment.status = AppointmentStatus.completed
    db.commit()
    db.refresh(summary)

    # Longitudinal memory: only embed on a successful summary - there's
    # nothing meaningful to embed from a failed LLM call.
    if summary.llm_status == LLMStatus.success and summary.summary_text:
        embed_and_store(appointment.patient_id, appointment.id, summary.summary_text, db)

    # Medication reminders: scheduled from the prescription regardless of
    # whether the LLM summary succeeded - the prescription itself is
    # doctor-entered structured data, not LLM output, so it doesn't
    # depend on the LLM call working.
    if prescription_dicts:
        schedule_reminders_for_prescription(appointment.id, prescription_dicts, db)

    return PatientSummaryOut(
        appointment_id=appointment.id,
        summary_text=summary.summary_text,
        medication_schedule=summary.medication_schedule,
        llm_status=summary.llm_status,
    )


@router.get("/{appointment_id}/summary", response_model=PatientSummaryOut)
def get_patient_summary(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.patient)),
):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.patient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your appointment")

    summary = db.query(PatientSummary).filter(PatientSummary.appointment_id == appointment.id).first()
    if not summary:
        raise HTTPException(status_code=404, detail="No post-visit summary yet for this appointment")

    return PatientSummaryOut(
        appointment_id=appointment.id,
        summary_text=summary.summary_text,
        medication_schedule=summary.medication_schedule,
        llm_status=summary.llm_status,
    )


@router.post("/{appointment_id}/confirm-urgency", response_model=UrgencyConfirmOut)
def confirm_urgency(
    appointment_id: str,
    payload: UrgencyConfirmRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.doctor)),
):
    appointment = _get_owned_appointment(appointment_id, current_user, db)

    pre_visit = db.query(PreVisitSummary).filter(PreVisitSummary.appointment_id == appointment.id).first()
    if not pre_visit or not pre_visit.urgency_level:
        raise HTTPException(status_code=400, detail="No AI urgency prediction exists for this appointment")

    existing = db.query(UrgencyCalibration).filter(UrgencyCalibration.appointment_id == appointment.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Urgency already confirmed for this appointment")

    agreed = pre_visit.urgency_level == payload.confirmed_urgency
    calibration = UrgencyCalibration(
        appointment_id=appointment.id,
        predicted_urgency=pre_visit.urgency_level,
        doctor_confirmed_urgency=payload.confirmed_urgency,
        agreed=agreed,
    )
    db.add(calibration)
    db.commit()
    db.refresh(calibration)

    return UrgencyConfirmOut(
        appointment_id=appointment.id,
        predicted_urgency=calibration.predicted_urgency,
        doctor_confirmed_urgency=calibration.doctor_confirmed_urgency,
        agreed=calibration.agreed,
    )