import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey, Text, JSON, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.symptom import LLMStatus


class PostVisitNote(Base):
    __tablename__ = "post_visit_notes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True, nullable=False)
    doctor_notes = Column(Text, nullable=False)
    # prescription: [{"drug": str, "dosage": str, "frequency": str, "duration_days": int}]
    prescription = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    appointment = relationship("Appointment", back_populates="post_visit_note")


class PatientSummary(Base):
    __tablename__ = "patient_summaries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True, nullable=False)
    summary_text = Column(Text, nullable=True)
    medication_schedule = Column(JSON, nullable=True)
    llm_status = Column(Enum(LLMStatus), nullable=False, default=LLMStatus.pending_retry)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    appointment = relationship("Appointment", back_populates="patient_summary")
