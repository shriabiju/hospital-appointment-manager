"""
FastAPI app entrypoint. Wires up routers, CORS, and starts the APScheduler
background jobs on startup.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    auth,
    doctors,
    admin,
    appointments,
    visits,
    reminders,
    calendar,
)
from app.jobs.scheduler import scheduler


app = FastAPI(title="Healthcare Appointment & Follow-up Manager")


# Allow requests from the deployed frontend and local development frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://doctor-appointment-manager.shria-biju.workers.dev",
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(doctors.router, prefix="/api/doctors", tags=["doctors"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(appointments.router, prefix="/api/appointments", tags=["appointments"])
app.include_router(visits.router, prefix="/api/visits", tags=["visits"])
app.include_router(reminders.router, prefix="/api/reminders", tags=["reminders"])
app.include_router(calendar.router, prefix="/api/calendar", tags=["calendar"])


@app.on_event("startup")
def on_startup():
    scheduler.start()


@app.on_event("shutdown")
def on_shutdown():
    scheduler.shutdown(wait=False)


@app.get("/health")
def health_check():
    return {"status": "ok"}