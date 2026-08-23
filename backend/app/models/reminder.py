import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class ReminderStatus(str, enum.Enum):
    pending = "pending"
    sent = "sent"
    taken = "taken"
    missed = "missed"


class MedicationReminder(Base):
    __tablename__ = "medication_reminders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id"), nullable=False, index=True)
    drug_name = Column(String, nullable=False)
    scheduled_time = Column(DateTime, nullable=False, index=True)
    status = Column(Enum(ReminderStatus), nullable=False, default=ReminderStatus.pending)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    appointment = relationship("Appointment")
