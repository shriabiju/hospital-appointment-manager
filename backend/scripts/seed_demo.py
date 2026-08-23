"""
Seeds the database with a small, realistic demo scenario so a fresh clone
isn't a wall of empty states: 1 admin, 3 doctors (with real specialisations
and working hours), 1 demo patient, and a handful of appointments across
different statuses (upcoming/confirmed, completed with a post-visit summary,
one with a pending medication reminder) so the patient dashboard, doctor
search, and reminders screens all have something to show.

Usage (from backend/, with venv active and DB migrated):
    python scripts/seed_demo.py

Safe to re-run: it checks for the demo patient's email first and exits
without changes if the seed has already been applied.
"""
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.models.doctor import DoctorProfile
from app.models.appointment import Appointment, AppointmentStatus, UrgencyLevel
from app.models.symptom import SymptomForm, PreVisitSummary, LLMStatus
from app.models.post_visit import PostVisitNote, PatientSummary
from app.models.reminder import MedicationReminder, ReminderStatus

DEMO_PATIENT_EMAIL = "demo.patient@example.com"
DEMO_PASSWORD = "DemoPass123"

WORKING_HOURS = {
    "mon": ["09:00", "17:00"],
    "tue": ["09:00", "17:00"],
    "wed": ["09:00", "17:00"],
    "thu": ["09:00", "17:00"],
    "fri": ["09:00", "15:00"],
}


def run():
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == DEMO_PATIENT_EMAIL).first()
        if existing:
            print("Demo data already seeded (found demo patient) - skipping.")
            return

        admin = User(
            email="admin@example.com",
            password_hash=hash_password(DEMO_PASSWORD),
            role=UserRole.admin,
            name="Clinic Admin",
        )
        db.add(admin)

        doctors_data = [
            ("dr.mehta@example.com", "Dr. Anjali Mehta", "Cardiology", 30),
            ("dr.rao@example.com", "Dr. Vikram Rao", "General Medicine", 20),
            ("dr.fernandes@example.com", "Dr. Sofia Fernandes", "Dermatology", 30),
        ]
        doctor_profiles = []
        for email, name, specialisation, slot_minutes in doctors_data:
            doc_user = User(
                email=email,
                password_hash=hash_password(DEMO_PASSWORD),
                role=UserRole.doctor,
                name=name,
            )
            db.add(doc_user)
            db.flush()  # get doc_user.id without a full commit

            profile = DoctorProfile(
                user_id=doc_user.id,
                specialisation=specialisation,
                working_hours=WORKING_HOURS,
                slot_duration_minutes=slot_minutes,
            )
            db.add(profile)
            doctor_profiles.append(profile)

        patient = User(
            email=DEMO_PATIENT_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
            role=UserRole.patient,
            name="Demo Patient",
            phone="+1-555-0100",
        )
        db.add(patient)
        db.flush()

        now = datetime.utcnow()
        cardiology, general_medicine, dermatology = doctor_profiles

        # 1. Upcoming confirmed appointment with a completed pre-visit summary
        upcoming = Appointment(
            patient_id=patient.id,
            doctor_id=cardiology.id,
            slot_start=now + timedelta(days=3, hours=2),
            slot_end=now + timedelta(days=3, hours=2, minutes=30),
            status=AppointmentStatus.confirmed,
            urgency_level=UrgencyLevel.medium,
        )
        db.add(upcoming)
        db.flush()
        db.add(SymptomForm(
            appointment_id=upcoming.id,
            raw_symptoms="Intermittent chest tightness during exercise, lasting a few minutes, "
                          "resolves with rest. No pain at rest.",
        ))
        db.add(PreVisitSummary(
            appointment_id=upcoming.id,
            urgency_level=UrgencyLevel.medium,
            chief_complaint="Exertional chest tightness",
            suggested_questions=[
                "How long have you been experiencing this?",
                "Does it happen at a predictable level of exertion?",
                "Any family history of heart disease?",
            ],
            llm_status=LLMStatus.success,
        ))

        # 2. Completed visit with post-visit summary + prescription + one
        #    pending medication reminder (shows up on the Reminders page)
        completed = Appointment(
            patient_id=patient.id,
            doctor_id=general_medicine.id,
            slot_start=now - timedelta(days=5),
            slot_end=now - timedelta(days=5) + timedelta(minutes=20),
            status=AppointmentStatus.completed,
            urgency_level=UrgencyLevel.low,
        )
        db.add(completed)
        db.flush()
        db.add(SymptomForm(
            appointment_id=completed.id,
            raw_symptoms="Sore throat and mild fever for 2 days.",
        ))
        db.add(PreVisitSummary(
            appointment_id=completed.id,
            urgency_level=UrgencyLevel.low,
            chief_complaint="Sore throat with low-grade fever",
            suggested_questions=[
                "Any difficulty swallowing?",
                "Any known allergies to antibiotics?",
                "Has anyone at home been sick recently?",
            ],
            llm_status=LLMStatus.success,
        ))
        prescription = [
            {"drug": "Amoxicillin 500mg", "dosage": "1 tablet", "frequency": "twice daily", "duration_days": 7},
        ]
        db.add(PostVisitNote(
            appointment_id=completed.id,
            doctor_notes="Mild pharyngitis, likely viral. Prescribed antibiotics as a precaution "
                         "given low-grade fever. Advised rest and fluids.",
            prescription=prescription,
        ))
        db.add(PatientSummary(
            appointment_id=completed.id,
            summary_text="You have a mild throat infection. Take the prescribed antibiotic twice a "
                         "day for 7 days, get plenty of rest, and stay hydrated. Come back if the "
                         "fever rises or lasts more than 3 more days.",
            medication_schedule=[
                {"drug": "Amoxicillin 500mg", "instructions": "1 tablet, twice daily, for 7 days"},
            ],
            llm_status=LLMStatus.success,
        ))
        db.add(MedicationReminder(
            appointment_id=completed.id,
            drug_name="Amoxicillin 500mg",
            scheduled_time=now + timedelta(hours=4),
            status=ReminderStatus.pending,
        ))

        # 3. A second upcoming appointment with a different doctor, no
        #    symptom form submitted yet (shows the "book/complete" flow mid-way)
        db.add(Appointment(
            patient_id=patient.id,
            doctor_id=dermatology.id,
            slot_start=now + timedelta(days=7, hours=4),
            slot_end=now + timedelta(days=7, hours=4, minutes=30),
            status=AppointmentStatus.confirmed,
        ))

        db.commit()
        print("Demo data seeded.")
        print(f"  Patient login:  {DEMO_PATIENT_EMAIL} / {DEMO_PASSWORD}")
        print(f"  Doctor login:   dr.mehta@example.com / {DEMO_PASSWORD}")
        print(f"  Admin login:    admin@example.com / {DEMO_PASSWORD}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run()