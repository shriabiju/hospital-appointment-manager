"""
Pydantic schemas for doctor profile / search endpoints.
"""
import uuid
from datetime import date

from pydantic import BaseModel, Field


class DoctorProfileCreate(BaseModel):
    user_id: uuid.UUID
    specialisation: str
    working_hours: dict = Field(
        default_factory=dict,
        description='e.g. {"mon": ["09:00","17:00"], "tue": ["09:00","17:00"]}',
    )
    slot_duration_minutes: int = 30


class DoctorProfileUpdate(BaseModel):
    specialisation: str | None = None
    working_hours: dict | None = None
    slot_duration_minutes: int | None = None


class DoctorProfileOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    specialisation: str
    working_hours: dict
    slot_duration_minutes: int

    class Config:
        from_attributes = True


class DoctorLeaveCreate(BaseModel):
    leave_date: date
    reason: str | None = None


class DoctorLeaveOut(BaseModel):
    id: uuid.UUID
    doctor_id: uuid.UUID
    leave_date: date
    reason: str | None = None

    class Config:
        from_attributes = True
