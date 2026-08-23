"""
Pydantic schemas for symptom submission / pre-visit summary.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.appointment import UrgencyLevel
from app.models.symptom import LLMStatus


class SymptomFormCreate(BaseModel):
    raw_symptoms: str


class PreVisitSummaryOut(BaseModel):
    appointment_id: uuid.UUID
    urgency_level: UrgencyLevel | None = None
    chief_complaint: str | None = None
    suggested_questions: list[str] | None = None
    llm_status: LLMStatus
    # Triage feature: set only when urgency_level == High
    triage_triggered: bool = False
    earlier_slot_suggestion: datetime | None = None
