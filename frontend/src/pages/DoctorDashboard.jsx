/**
 * Doctor portal home: today's/upcoming confirmed appointments, soonest
 * first. Links into DoctorAppointmentDetail, passing the appointment
 * object via route state (same pattern as DoctorSearch -> BookingForm -
 * no single-appointment GET endpoint exists, only the list).
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'

function formatSlot(isoString) {
  return new Date(isoString).toLocaleString(undefined, {
    weekday: 'short', month: 'short', day: 'numeric',
    hour: 'numeric', minute: '2-digit',
  })
}

export default function DoctorDashboard() {
  const [appointments, setAppointments] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api
      .get('/appointments')
      .then((res) => setAppointments(res.data))
      .catch(() => setError('Could not load your appointments. Please try again.'))
  }, [])

  const upcoming = (appointments || [])
    .filter((a) => a.status === 'confirmed')
    .sort((a, b) => new Date(a.slot_start) - new Date(b.slot_start))

  const completed = (appointments || []).filter((a) => a.status === 'completed')

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">Your schedule</h1>
      <p className="portal-page__subtitle">Confirmed appointments, soonest first.</p>

      {error && <div className="auth-error" role="alert">{error}</div>}

      {appointments === null && !error && <div className="portal-loading">Loading your schedule...</div>}

      {appointments !== null && (
        <>
          {upcoming.length === 0 ? (
            <div className="portal-empty">No upcoming confirmed appointments.</div>
          ) : (
            upcoming.map((appt) => (
              <Link
                key={appt.id}
                to={`/doctor/appointments/${appt.id}`}
                state={{ appointment: appt }}
                style={{ textDecoration: 'none', color: 'inherit', display: 'block' }}
              >
                <div className="portal-card">
                  <div className="portal-card__row">
                    <div>
                      <p className="portal-card__title">{appt.patient_name}</p>
                      <p className="portal-card__meta">{formatSlot(appt.slot_start)}</p>
                    </div>
                    {appt.urgency_level && (
                      <span className={`urgency-badge urgency-badge--${appt.urgency_level.toLowerCase()}`}>
                        {appt.urgency_level}
                      </span>
                    )}
                  </div>
                </div>
              </Link>
            ))
          )}

          {completed.length > 0 && (
            <>
              <h2 style={{ fontSize: '1rem', margin: '1.75rem 0 0.75rem' }}>Recently completed</h2>
              {completed.slice(0, 5).map((appt) => (
                <div className="portal-card" key={appt.id}>
                  <div className="portal-card__row">
                    <div>
                      <p className="portal-card__title">{appt.patient_name}</p>
                      <p className="portal-card__meta">{formatSlot(appt.slot_start)}</p>
                    </div>
                    <span className="status-badge status-badge--completed">completed</span>
                  </div>
                </div>
              ))}
            </>
          )}
        </>
      )}
    </div>
  )
}