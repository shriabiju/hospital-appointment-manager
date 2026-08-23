"""
Import every model module here so app.core.database.Base.metadata is fully
populated for Alembic autogenerate and for create_all() in tests.
"""
from app.models.user import User, UserRole  # noqa: F401
from app.models.doctor import DoctorProfile, DoctorLeave  # noqa: F401
from app.models.appointment import Appointment, AppointmentStatus, UrgencyLevel  # noqa: F401
from app.models.symptom import SymptomForm, PreVisitSummary, LLMStatus  # noqa: F401
from app.models.post_visit import PostVisitNote, PatientSummary  # noqa: F401
from app.models.visit_embedding import VisitEmbedding  # noqa: F401
from app.models.reminder import MedicationReminder, ReminderStatus  # noqa: F401
from app.models.adherence import AdherenceScore  # noqa: F401
from app.models.calibration import UrgencyCalibration, CalibrationFlag  # noqa: F401
from app.models.notification import (  # noqa: F401
    NotificationLog,
    NotificationType,
    NotificationEvent,
    NotificationStatus,
    CalendarEvent,
)
from app.models.google_credential import GoogleCredential  # noqa: F401
