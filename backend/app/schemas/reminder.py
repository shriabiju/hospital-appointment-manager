"""
Pydantic schemas for medication reminder endpoints.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.reminder import ReminderStatus


class ReminderOut(BaseModel):
    id: uuid.UUID
    appointment_id: uuid.UUID
    drug_name: str
    scheduled_time: datetime
    status: ReminderStatus
    created_at: datetime

    class Config:
        from_attributes = True


class ReminderResponseRequest(BaseModel):
    taken: bool


class AdherenceOut(BaseModel):
    patient_id: uuid.UUID
    period_start: datetime
    period_end: datetime
    adherence_pct: float
