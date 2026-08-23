"""
Admin-only (require_role(UserRole.admin)):
POST /api/admin/doctors             - create doctor profile for an existing
                                       user with role=doctor
PUT  /api/admin/doctors/{id}        - update specialisation/hours/slot_duration
POST /api/admin/doctors/{id}/leave  - mark a leave day -> triggers
                                       handle_doctor_leave (cancel + notify
                                       affected patients)
GET  /api/admin/doctors/{id}/leaves - list leave days for a doctor
GET  /api/admin/calibration         - AI accountability dashboard: agreement
                                       rate per predicted urgency level, plus
                                       any categories flagged for review
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_role
from app.models.user import User, UserRole
from app.models.doctor import DoctorProfile, DoctorLeave
from app.schemas.doctor import (
    DoctorProfileCreate,
    DoctorProfileUpdate,
    DoctorProfileOut,
    DoctorLeaveCreate,
    DoctorLeaveOut,
)
from app.schemas.calibration import CalibrationDashboardOut
from app.jobs.leave_conflict_job import handle_doctor_leave
from app.services.calibration_service import compute_agreement_rates, get_recent_flags

router = APIRouter()


def _to_out(profile: DoctorProfile) -> DoctorProfileOut:
    return DoctorProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        name=profile.user.name,
        specialisation=profile.specialisation,
        working_hours=profile.working_hours,
        slot_duration_minutes=profile.slot_duration_minutes,
    )


@router.post("/doctors", response_model=DoctorProfileOut, status_code=status.HTTP_201_CREATED)
def create_doctor_profile(
    payload: DoctorProfileCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.admin)),
):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role != UserRole.doctor:
        raise HTTPException(status_code=400, detail="User does not have role=doctor")

    existing = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Doctor profile already exists for this user")

    profile = DoctorProfile(
        user_id=user.id,
        specialisation=payload.specialisation,
        working_hours=payload.working_hours,
        slot_duration_minutes=payload.slot_duration_minutes,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return _to_out(profile)


@router.put("/doctors/{doctor_id}", response_model=DoctorProfileOut)
def update_doctor_profile(
    doctor_id: str,
    payload: DoctorProfileUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.admin)),
):
    profile = (
        db.query(DoctorProfile)
        .options(joinedload(DoctorProfile.user))
        .filter(DoctorProfile.id == doctor_id)
        .first()
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Doctor profile not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return _to_out(profile)


@router.post("/doctors/{doctor_id}/leave", response_model=DoctorLeaveOut, status_code=status.HTTP_201_CREATED)
def mark_doctor_leave(
    doctor_id: str,
    payload: DoctorLeaveCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.admin)),
):
    profile = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Doctor profile not found")

    leave = DoctorLeave(doctor_id=doctor_id, leave_date=payload.leave_date, reason=payload.reason)
    db.add(leave)
    db.commit()
    db.refresh(leave)

    # Cancel + log notifications for any confirmed appointments that day.
    handle_doctor_leave(doctor_id, payload.leave_date, db)

    return leave


@router.get("/doctors/{doctor_id}/leaves", response_model=list[DoctorLeaveOut])
def list_doctor_leaves(
    doctor_id: str,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.admin)),
):
    return db.query(DoctorLeave).filter(DoctorLeave.doctor_id == doctor_id).all()


@router.get("/calibration", response_model=CalibrationDashboardOut)
def calibration_dashboard(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.admin)),
):
    stats = compute_agreement_rates(db)
    flags = get_recent_flags(db)
    return CalibrationDashboardOut(stats=stats, flags=flags)
