"""
- retry_failed_notifications(db, max_retries=5): finds notification_log
  rows with status=retrying, looks up the recipient's email, attempts to
  send via email_service. On success -> status=sent. On failure ->
  retry_count += 1; once retry_count reaches max_retries the row is
  marked status=failed (terminal - stops being picked up again) so it
  surfaces for manual review instead of retrying forever.
- retry_failed_llm_calls(db): finds pre_visit_summaries / patient_summaries
  with llm_status=pending_retry, re-attempts the original LLM call using
  the source data still on the appointment (symptom form / doctor notes +
  prescription). On success, re-runs the same side effects the original
  successful call would have triggered - RAG embedding for post-visit,
  triage check for pre-visit - so a delayed success behaves identically
  to an immediate one, not as a second-class path.
"""
import logging

from sqlalchemy.orm import Session

from app.models.user import User
from app.models.notification import NotificationLog, NotificationStatus
from app.models.symptom import PreVisitSummary, SymptomForm, LLMStatus
from app.models.post_visit import PostVisitNote, PatientSummary
from app.models.appointment import Appointment, UrgencyLevel
from app.services.email_service import send_notification_email
from app.services.llm_service import generate_pre_visit_summary, generate_post_visit_summary
from app.services.rag_service import retrieve_relevant_history, embed_and_store
from app.services.triage_service import on_urgency_determined

logger = logging.getLogger(__name__)


def retry_failed_notifications(db: Session, max_retries: int = 5) -> int:
    pending = (
        db.query(NotificationLog)
        .filter(NotificationLog.status == NotificationStatus.retrying)
        .all()
    )

    sent_count = 0
    for log in pending:
        user = db.query(User).filter(User.id == log.user_id).first()
        if not user:
            log.status = NotificationStatus.failed
            continue

        success = send_notification_email(user.email, log.event)
        if success:
            log.status = NotificationStatus.sent
            sent_count += 1
        else:
            log.retry_count += 1
            if log.retry_count >= max_retries:
                log.status = NotificationStatus.failed
                logger.warning(
                    "Notification %s for user %s gave up after %d retries - needs manual review",
                    log.id, log.user_id, log.retry_count,
                )

    db.commit()
    return sent_count


def retry_failed_llm_calls(db: Session) -> dict:
    pre_visit_retried = 0
    post_visit_retried = 0

    pending_pre = (
        db.query(PreVisitSummary)
        .filter(PreVisitSummary.llm_status == LLMStatus.pending_retry)
        .all()
    )
    for summary in pending_pre:
        symptom_form = (
            db.query(SymptomForm)
            .filter(SymptomForm.appointment_id == summary.appointment_id)
            .first()
        )
        if not symptom_form:
            continue

        appointment = db.query(Appointment).filter(Appointment.id == summary.appointment_id).first()
        history_context = retrieve_relevant_history(appointment.patient_id, symptom_form.raw_symptoms, db)
        result = generate_pre_visit_summary(symptom_form.raw_symptoms, history_context)

        if result["status"] == "success":
            summary.urgency_level = UrgencyLevel(result["urgency_level"])
            summary.chief_complaint = result.get("chief_complaint")
            summary.suggested_questions = result.get("suggested_questions")
            summary.llm_status = LLMStatus.success
            appointment.urgency_level = summary.urgency_level
            db.commit()
            pre_visit_retried += 1

            if summary.urgency_level == UrgencyLevel.high:
                on_urgency_determined(appointment, db)

    pending_post = (
        db.query(PatientSummary)
        .filter(PatientSummary.llm_status == LLMStatus.pending_retry)
        .all()
    )
    for summary in pending_post:
        note = (
            db.query(PostVisitNote)
            .filter(PostVisitNote.appointment_id == summary.appointment_id)
            .first()
        )
        if not note:
            continue

        appointment = db.query(Appointment).filter(Appointment.id == summary.appointment_id).first()
        result = generate_post_visit_summary(note.doctor_notes, note.prescription)

        if result["status"] == "success":
            summary.summary_text = result.get("summary_text")
            summary.medication_schedule = result.get("medication_schedule")
            summary.llm_status = LLMStatus.success
            db.commit()
            post_visit_retried += 1

            if summary.summary_text:
                embed_and_store(appointment.patient_id, appointment.id, summary.summary_text, db)

    return {"pre_visit_retried": pre_visit_retried, "post_visit_retried": post_visit_retried}
