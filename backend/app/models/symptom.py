import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.appointment import UrgencyLevel


class LLMStatus(str, enum.Enum):
    success = "success"
    failed = "failed"
    pending_retry = "pending_retry"


class SymptomForm(Base):
    __tablename__ = "symptom_forms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True, nullable=False)
    raw_symptoms = Column(Text, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    appointment = relationship("Appointment", back_populates="symptom_form")


class PreVisitSummary(Base):
    __tablename__ = "pre_visit_summaries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True, nullable=False)
    urgency_level = Column(Enum(UrgencyLevel), nullable=True)
    chief_complaint = Column(Text, nullable=True)
    suggested_questions = Column(JSON, nullable=True)  # list[str]
    llm_status = Column(Enum(LLMStatus), nullable=False, default=LLMStatus.pending_retry)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    appointment = relationship("Appointment", back_populates="pre_visit_summary")
