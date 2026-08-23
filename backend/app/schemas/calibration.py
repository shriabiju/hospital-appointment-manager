"""
Pydantic schemas for the admin calibration/accountability dashboard.

Note: agreement is grouped by predicted urgency level (Low/Medium/High)
rather than a true clinical symptom category, since no symptom
classifier exists in this project - urgency level is the closest
available proxy and is populated on every calibration row already.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel


class CategoryAgreementStat(BaseModel):
    category: str
    agreement_rate: float
    sample_size: int


class CalibrationFlagOut(BaseModel):
    id: uuid.UUID
    symptom_category: str
    agreement_rate: float
    sample_size: int
    flagged_at: datetime

    class Config:
        from_attributes = True


class CalibrationDashboardOut(BaseModel):
    stats: list[CategoryAgreementStat]
    flags: list[CalibrationFlagOut]
