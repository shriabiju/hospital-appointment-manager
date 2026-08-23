import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class NotificationType(str, enum.Enum):
    email = "email"
    calendar = "calendar"


class NotificationEvent(str, enum.Enum):
    booking_confirm = "booking_confirm"
    reminder = "reminder"
    cancellation = "cancellation"
    leave_conflict = "leave_conflict"
    triage_alert = "triage_alert"


class NotificationStatus(str, enum.Enum):
    sent = "sent"
    failed = "failed"
    retrying = "retrying"


class NotificationLog(Base):
    __tablename__ = "notification_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    type = Column(Enum(NotificationType), nullable=False)
    event = Column(Enum(NotificationEvent), nullable=False)
    status = Column(Enum(NotificationStatus), nullable=False, default=NotificationStatus.retrying)
    retry_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User")


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True, nullable=False)
    patient_calendar_event_id = Column(String, nullable=True)
    doctor_calendar_event_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    appointment = relationship("Appointment", back_populates="calendar_event")
