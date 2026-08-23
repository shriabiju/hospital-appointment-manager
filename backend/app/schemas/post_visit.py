"""
Pydantic schemas for doctor post-visit notes, patient-facing summary, and
the urgency calibration (AI accountability) endpoint.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.appointment import UrgencyLevel
from app.models.symptom import LLMStatus


class PrescriptionItem(BaseModel):
    drug: str
    dosage: str
    frequency: str
    duration_days: int


class PostVisitNotesCreate(BaseModel):
    doctor_notes: str
    prescription: list[PrescriptionItem] = []


class PostVisitNoteOut(BaseModel):
    appointment_id: uuid.UUID
    doctor_notes: str
    prescription: list[PrescriptionItem]
    created_at: datetime

    class Config:
        from_attributes = True


class PatientSummaryOut(BaseModel):
    appointment_id: uuid.UUID
    summary_text: str | None = None
    medication_schedule: list[dict] | None = None
    llm_status: LLMStatus


class UrgencyConfirmRequest(BaseModel):
    confirmed_urgency: UrgencyLevel


class UrgencyConfirmOut(BaseModel):
    appointment_id: uuid.UUID
    predicted_urgency: UrgencyLevel
    doctor_confirmed_urgency: UrgencyLevel
    agreed: bool
