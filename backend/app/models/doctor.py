import uuid
from datetime import date, datetime

from sqlalchemy import Column, String, DateTime, Date, Integer, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class DoctorProfile(Base):
    __tablename__ = "doctor_profiles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    specialisation = Column(String, nullable=False, index=True)
    # working_hours: {"mon": ["09:00", "17:00"], "tue": [...], ...}
    working_hours = Column(JSON, nullable=False, default=dict)
    slot_duration_minutes = Column(Integer, nullable=False, default=30)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="doctor_profile")
    leaves = relationship("DoctorLeave", back_populates="doctor", cascade="all, delete-orphan")
    appointments = relationship("Appointment", back_populates="doctor")


class DoctorLeave(Base):
    __tablename__ = "doctor_leaves"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("doctor_profiles.id"), nullable=False)
    leave_date = Column(Date, nullable=False, index=True)
    reason = Column(String, nullable=True)

    doctor = relationship("DoctorProfile", back_populates="leaves")
