# Healthcare Appointment & Follow-up Manager

## 🌐 Live Demo

**[https://doctor-appointment-manager.shriabiju.workers.dev](https://doctor-appointment-manager.shriabiju.workers.dev)**

No setup needed — log straight in with the demo accounts below and try the patient, doctor, and admin portals immediately.

| Role    | Email                       | Password      |
|---------|------------------------------|----------------|
| Patient | `demo.patient@example.com`   | `DemoPass123`  |
| Doctor  | `dr.mehta@example.com`       | `DemoPass123`  |
| Admin   | `admin@example.com`          | `DemoPass123`  |

Role-based clinic platform (patient / doctor / admin) with AI-assisted
pre-visit and post-visit summaries, medication reminders, email
notifications, and Google Calendar sync.

## Stand-out features (beyond the base spec)
1. **Urgency-driven smart triage** — a "High" urgency AI result actively
   triggers an earlier-slot check and an immediate doctor alert, instead of
   just being displayed.
2. **Longitudinal patient memory (RAG)** — pre-visit summaries are enriched
   with the patient's relevant past visit history via embeddings.
3. **Medication adherence loop** — adherence tracking feeds forward into
   the next visit's AI context.
4. **AI accountability / calibration loop** — doctors confirm or override
   the AI's urgency prediction; the system tracks agreement rates per
   symptom category and flags drift.

## Tech stack
- Backend: FastAPI + SQLAlchemy + PostgreSQL (+ pgvector)
- Frontend: React (Vite)
- LLM: Groq API
- Background jobs: APScheduler (in-process)
- Email: SendGrid
- Calendar: Google Calendar API (OAuth2)

## Project structure
```text
backend/
  app/
    api/routes/     - FastAPI routers (one file per resource)
    core/           - config, DB session, security/JWT
    models/         - SQLAlchemy models (documented per-file)
    schemas/        - Pydantic request/response schemas
    services/       - business logic (LLM, booking, RAG, triage,
                      calibration, email, calendar) — adherence
                      rollup logic lives in jobs/reminder_jobs.py
                      rather than a separate service module
    jobs/           - APScheduler job definitions
  alembic/          - DB migrations
frontend/
  src/
    pages/          - one component per screen, organized by portal
    components/     - shared UI (Navbar, ProtectedRoute, SlotPicker)
    context/        - AuthContext (JWT + role)
    services/       - api.js (axios client)
```

## Frontend routes
All three portals are fully wired (`frontend/src/App.jsx`), gated by
`ProtectedRoute` on JWT role:

| Portal  | Route                                   | Page                     |
|---------|------------------------------------------|--------------------------|
| Patient | `/patient`                                | PatientDashboard         |
| Patient | `/patient/search`                         | DoctorSearch             |
| Patient | `/patient/book/:doctorId`                 | BookingForm              |
| Patient | `/patient/appointments/:id/symptoms`      | SymptomForm              |
| Patient | `/patient/appointments/:id/summary`       | PostVisitSummaryView     |
| Patient | `/patient/reminders`                      | ReminderList             |
| Doctor  | `/doctor`                                  | DoctorDashboard          |
| Doctor  | `/doctor/appointments/:id`                | DoctorAppointmentDetail  |
| Doctor  | `/doctor/appointments/:id/notes`          | PostVisitNotesForm       |
| Admin   | `/admin`                                   | AdminDashboard           |
| Admin   | `/admin/doctors`                          | DoctorManagement         |
| Admin   | `/admin/doctors/:doctorId/leave`          | LeaveManagement          |
| Admin   | `/admin/calibration`                      | CalibrationDashboard     |

## Screenshots

### Admin Portal

#### Admin Dashboard

<img src="frontend/public/screenshots/admin/admin_dashboard.png" alt="Admin Dashboard" width="100%">

#### Doctor Profiles

<img src="frontend/public/screenshots/admin/admin_doctor_profiles.png" alt="Admin Doctor Profiles" width="100%">

#### Edit Doctor Profile

<img src="frontend/public/screenshots/admin/admin_edit_doctor_profile.png" alt="Edit Doctor Profile" width="100%">

#### AI Calibration Dashboard

<img src="frontend/public/screenshots/admin/admin_calibration.png" alt="AI Calibration Dashboard" width="100%">

### Doctor Portal

#### Doctor Dashboard

<img src="frontend/public/screenshots/doctor/doc_dashboard.png" alt="Doctor Dashboard" width="100%">

#### Post-Visit Notes

<img src="frontend/public/screenshots/doctor/doc_postvisit_notes.png" alt="Doctor Post-Visit Notes" width="100%">

#### Post-Visit Summary

<img src="frontend/public/screenshots/doctor/doc_previsit_summary.png" alt="Doctor Post-Visit Summary" width="100%">

### Patient Portal

#### Patient Dashboard

<img src="frontend/public/screenshots/patient/patient_dashboard.png" alt="Patient Dashboard" width="100%">

#### Find a Doctor

<img src="frontend/public/screenshots/patient/patient_find_doc.png" alt="Find a Doctor" width="100%">

#### Medication Reminders

<img src="frontend/public/screenshots/patient/patient_reminders.png" alt="Patient Medication Reminders" width="100%">

## Setup

### Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in DATABASE_URL, GROQ_API_KEY, SENDGRID_API_KEY,
                        # GOOGLE_CLIENT_ID/SECRET
alembic upgrade head
uvicorn app.main:app --reload
```

Note: the RAG feature (`sentence-transformers`) downloads the
`all-MiniLM-L6-v2` model (~90MB) from huggingface.co on first use, so the
backend host needs outbound internet access the first time a symptom
form is submitted.

### Frontend
```bash
cd frontend
npm install
cp .env.example .env   # set VITE_API_BASE_URL
npm run dev
```

### Google Calendar setup
1. Create a project in Google Cloud Console, enable the Calendar API.
2. Create OAuth2 credentials (Web application), add
   `http://localhost:8000/api/calendar/oauth/callback` as an authorized
   redirect URI.
3. Copy the client ID/secret into backend `.env`.

## Demo data
For a quick look without manually registering and setting up doctors,
seed the database with a demo scenario (3 doctors with real
specialisations/hours, 1 patient, and a few appointments in different
states):
```bash
cd backend
python scripts/seed_demo.py
```

Then log in with:

| Role    | Email                       | Password      |
|---------|------------------------------|----------------|
| Patient | `demo.patient@example.com`   | `DemoPass123`  |
| Doctor  | `dr.mehta@example.com`       | `DemoPass123`  |
| Admin   | `admin@example.com`          | `DemoPass123`  |

The seed script is idempotent - re-running it after the first time is a
no-op, since it checks for the demo patient's email before inserting
anything.

## DB schema
See `backend/app/models/*.py` — each file's docstring documents its
table(s), columns, and relationships in full.

## API docs
Once the backend is running: `http://localhost:8000/docs` (FastAPI
auto-generated Swagger UI). Notable addition beyond the base spec:
`GET /api/visits/{appointment_id}/summary` lets a patient fetch their
post-visit summary after the fact — the original design only returned
it inline from the doctor's `POST .../notes` call, with no way for the
patient to retrieve it later.

## LLM prompts
- Pre-visit: "Analyse these symptoms and return: urgency level
  (Low/Medium/High), chief complaint, and three suggested questions for
  the doctor. Symptoms: `<symptoms>`" — extended with retrieved patient
  history context when available.
- Post-visit: "Convert these clinical notes into a patient-friendly
  summary with medication schedule and follow-up steps: `<notes>`"

## System design write-up
See `system_design.md`.