"""
Pydantic schemas for booking/hold/confirm/list endpoints.
"""
import uuid
from datetime import datetime, date

from pydantic import BaseModel

from app.models.appointment import AppointmentStatus, UrgencyLevel


class SlotHoldRequest(BaseModel):
    doctor_id: uuid.UUID
    slot_start: datetime


class AppointmentOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    slot_start: datetime
    slot_end: datetime
    status: AppointmentStatus
    held_until: datetime | None = None
    urgency_level: UrgencyLevel | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class AvailableSlotsResponse(BaseModel):
    doctor_id: uuid.UUID
    date: date
    slots: list[datetime]


class AppointmentListItemOut(BaseModel):
    """
    Enriched view for list screens - includes the other party's name so
    the frontend doesn't need a second round-trip per row.
    """
    id: uuid.UUID
    doctor_id: uuid.UUID
    patient_id: uuid.UUID
    doctor_name: str
    patient_name: str
    specialisation: str
    slot_start: datetime
    slot_end: datetime
    status: AppointmentStatus
    urgency_level: UrgencyLevel | None = None
