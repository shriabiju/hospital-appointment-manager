import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, DateTime, ForeignKey, Enum, Index, text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class AppointmentStatus(str, enum.Enum):
    held = "held"
    confirmed = "confirmed"
    cancelled = "cancelled"
    completed = "completed"


class UrgencyLevel(str, enum.Enum):
    low = "Low"
    medium = "Medium"
    high = "High"


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("doctor_profiles.id"), nullable=False)
    slot_start = Column(DateTime, nullable=False)
    slot_end = Column(DateTime, nullable=False)
    status = Column(Enum(AppointmentStatus), nullable=False, default=AppointmentStatus.held)
    held_until = Column(DateTime, nullable=True)
    urgency_level = Column(Enum(UrgencyLevel), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    patient = relationship("User", back_populates="appointments_as_patient", foreign_keys=[patient_id])
    doctor = relationship("DoctorProfile", back_populates="appointments")

    symptom_form = relationship("SymptomForm", back_populates="appointment", uselist=False, cascade="all, delete-orphan")
    pre_visit_summary = relationship("PreVisitSummary", back_populates="appointment", uselist=False, cascade="all, delete-orphan")
    post_visit_note = relationship("PostVisitNote", back_populates="appointment", uselist=False, cascade="all, delete-orphan")
    patient_summary = relationship("PatientSummary", back_populates="appointment", uselist=False, cascade="all, delete-orphan")
    calendar_event = relationship("CalendarEvent", back_populates="appointment", uselist=False, cascade="all, delete-orphan")
    calibration = relationship("UrgencyCalibration", back_populates="appointment", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        # DB-level double-booking guard: only one non-cancelled row per
        # (doctor, slot_start). Partial unique index — cancelled bookings
        # free the slot back up.
        Index(
            "uq_doctor_slot_active",
            "doctor_id", "slot_start",
            unique=True,
            postgresql_where=text("status != 'cancelled'"),
        ),
    )
