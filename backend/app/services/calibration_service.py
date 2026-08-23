"""
AI accountability / calibration loop - the fourth standout feature.

compute_agreement_rates(db): groups every urgency_calibration row by
predicted urgency level, computes the rolling agreement rate per group,
and writes a CalibrationFlag row for any group whose agreement rate falls
below threshold with enough sample size to be meaningful (not flagging on
2 disagreements). Called on-demand by the admin dashboard endpoint - for
a project this size, computing live on request is simpler and accurate
than a scheduled job maintaining a cached rollup, and the query is cheap
at any realistic data volume.
"""
from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.calibration import UrgencyCalibration, CalibrationFlag

FLAG_THRESHOLD = 0.7  # below 70% agreement gets flagged
MIN_SAMPLE_SIZE = 3   # don't flag on tiny sample sizes


def compute_agreement_rates(db: Session) -> list[dict]:
    rows = db.query(UrgencyCalibration).filter(UrgencyCalibration.agreed.isnot(None)).all()

    groups: dict[str, list[bool]] = defaultdict(list)
    for row in rows:
        groups[row.predicted_urgency.value].append(row.agreed)

    results = []
    for category, agreements in groups.items():
        sample_size = len(agreements)
        agreement_rate = round(sum(agreements) / sample_size, 3) if sample_size else 0.0
        results.append({
            "category": category,
            "agreement_rate": agreement_rate,
            "sample_size": sample_size,
        })

        if sample_size >= MIN_SAMPLE_SIZE and agreement_rate < FLAG_THRESHOLD:
            db.add(CalibrationFlag(
                symptom_category=category,
                agreement_rate=agreement_rate,
                sample_size=sample_size,
            ))

    db.commit()
    return results


def get_recent_flags(db: Session, limit: int = 20) -> list[CalibrationFlag]:
    return (
        db.query(CalibrationFlag)
        .order_by(CalibrationFlag.flagged_at.desc())
        .limit(limit)
        .all()
    )
