import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Float, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.appointment import UrgencyLevel
from sqlalchemy import Enum


class UrgencyCalibration(Base):
    __tablename__ = "urgency_calibration"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True, nullable=False)
    predicted_urgency = Column(Enum(UrgencyLevel), nullable=False)
    doctor_confirmed_urgency = Column(Enum(UrgencyLevel), nullable=True)
    agreed = Column(Boolean, nullable=True)
    symptom_category = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    appointment = relationship("Appointment", back_populates="calibration")


class CalibrationFlag(Base):
    """
    A symptom_category whose rolling agreement rate has dropped below
    threshold - surfaced on the admin calibration dashboard for prompt
    review. Recomputed periodically by calibration_service.
    """
    __tablename__ = "calibration_flags"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symptom_category = Column(String, nullable=False, index=True)
    agreement_rate = Column(Float, nullable=False)
    sample_size = Column(Integer, nullable=False)
    flagged_at = Column(DateTime, default=datetime.utcnow, nullable=False)
