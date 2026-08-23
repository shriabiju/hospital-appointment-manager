"""
GET /api/doctors?specialisation=   - search/list doctors (public to patients)

Slot listing (GET /api/doctors/{id}/slots?date=) is implemented once
booking_service exists, since slot generation needs to subtract existing
holds/bookings/leaves - it lives in the appointments round, not here.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.doctor import DoctorProfile
from app.schemas.doctor import DoctorProfileOut

router = APIRouter()


@router.get("", response_model=list[DoctorProfileOut])
def search_doctors(
    specialisation: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(DoctorProfile).options(joinedload(DoctorProfile.user))
    if specialisation:
        query = query.filter(DoctorProfile.specialisation.ilike(f"%{specialisation}%"))

    doctors = query.all()
    return [
        DoctorProfileOut(
            id=d.id,
            user_id=d.user_id,
            name=d.user.name,
            specialisation=d.specialisation,
            working_hours=d.working_hours,
            slot_duration_minutes=d.slot_duration_minutes,
        )
        for d in doctors
    ]
