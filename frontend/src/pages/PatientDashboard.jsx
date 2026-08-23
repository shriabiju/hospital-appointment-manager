/**
 * Patient portal home: upcoming appointments first, past visits below.
 * Pulls from GET /api/appointments (patient-scoped by the backend based
 * on the JWT, no id needed).
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'

const UPCOMING_STATUSES = ['held', 'confirmed']
const PAST_STATUSES = ['completed', 'cancelled']

function formatSlot(isoString) {
  const d = new Date(isoString)
  return d.toLocaleString(undefined, {
    weekday: 'short', month: 'short', day: 'numeric',
    hour: 'numeric', minute: '2-digit',
  })
}

function AppointmentCard({ appt }) {
  const card = (
    <div className="portal-card">
      <div className="portal-card__row">
        <div>
          <p className="portal-card__title">Dr. {appt.doctor_name}</p>
          <p className="portal-card__meta">{appt.specialisation} · {formatSlot(appt.slot_start)}</p>
        </div>
        <div style={{ display: 'flex', gap: '0.4rem' }}>
          {appt.urgency_level && (
            <span className={`urgency-badge urgency-badge--${appt.urgency_level.toLowerCase()}`}>
              {appt.urgency_level}
            </span>
          )}
          <span className={`status-badge status-badge--${appt.status}`}>{appt.status}</span>
        </div>
      </div>
    </div>
  )

  // Only completed visits have a post-visit summary worth linking to -
  // held/confirmed/cancelled appointments render as plain, non-clickable
  // cards.
  if (appt.status !== 'completed') {
    return card
  }

  return (
    <Link
      to={`/patient/appointments/${appt.id}/summary`}
      state={{ appointment: appt }}
      style={{ textDecoration: 'none', color: 'inherit', display: 'block' }}
    >
      {card}
    </Link>
  )
}

export default function PatientDashboard() {
  const [appointments, setAppointments] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api
      .get('/appointments')
      .then((res) => setAppointments(res.data))
      .catch(() => setError('Could not load your appointments. Please try again.'))
  }, [])

  const upcoming = appointments?.filter((a) => UPCOMING_STATUSES.includes(a.status)) || []
  const past = appointments?.filter((a) => PAST_STATUSES.includes(a.status)) || []

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">Your appointments</h1>
      <p className="portal-page__subtitle">
        <Link to="/patient/search">Find a doctor</Link> to book a new visit.
      </p>

      {error && <div className="auth-error" role="alert">{error}</div>}

      {appointments === null && !error && (
        <div className="portal-loading">Loading your appointments...</div>
      )}

      {appointments !== null && (
        <>
          <h2 style={{ fontSize: '1rem', margin: '0 0 0.75rem' }}>Upcoming</h2>
          {upcoming.length === 0 ? (
            <div className="portal-empty">
              No upcoming appointments yet. <Link to="/patient/search">Book one</Link>.
            </div>
          ) : (
            upcoming.map((appt) => <AppointmentCard key={appt.id} appt={appt} />)
          )}

          {past.length > 0 && (
            <>
              <h2 style={{ fontSize: '1rem', margin: '1.75rem 0 0.75rem' }}>Past</h2>
              {past.map((appt) => <AppointmentCard key={appt.id} appt={appt} />)}
            </>
          )}
        </>
      )}
    </div>
  )
}