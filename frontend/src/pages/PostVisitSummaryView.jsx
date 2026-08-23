// TODO: PostVisitSummaryView page component
/**
 * Patient's read-only view of the AI-generated post-visit summary for a
 * completed appointment (GET /api/visits/{id}/summary - added alongside
 * this page since no patient-facing GET for PatientSummary existed yet).
 * Linked from PatientDashboard's completed-appointment cards.
 */
import { useEffect, useState } from 'react'
import { useParams, useLocation, Link } from 'react-router-dom'
import api from '../services/api'

function formatSlot(isoString) {
  return new Date(isoString).toLocaleString(undefined, {
    weekday: 'short', month: 'short', day: 'numeric',
    hour: 'numeric', minute: '2-digit',
  })
}

export default function PostVisitSummaryView() {
  const { id: appointmentId } = useParams()
  const location = useLocation()
  const appointment = location.state?.appointment

  const [summary, setSummary] = useState(null)
  const [error, setError] = useState(null)
  const [notFound, setNotFound] = useState(false)

  useEffect(() => {
    api
      .get(`/visits/${appointmentId}/summary`)
      .then((res) => setSummary(res.data))
      .catch((err) => {
        if (err?.response?.status === 404) {
          setNotFound(true)
        } else {
          setError('Could not load your visit summary. Please try again.')
        }
      })
  }, [appointmentId])

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">
        Visit summary{appointment ? ` — Dr. ${appointment.doctor_name}` : ''}
      </h1>
      {appointment && (
        <p className="portal-page__subtitle">{formatSlot(appointment.slot_start)}</p>
      )}

      {error && <div className="auth-error" role="alert">{error}</div>}

      {!summary && !error && !notFound && (
        <div className="portal-loading">Loading your summary...</div>
      )}

      {notFound && (
        <div className="portal-empty">
          Your summary isn't ready yet. It's usually available shortly after your visit -
          check back soon.
        </div>
      )}

      {summary && (
        <>
          {summary.llm_status === 'success' ? (
            <div className="portal-card">
              <p className="portal-card__title">What happened at your visit</p>
              <p className="portal-card__meta" style={{ lineHeight: 1.6, fontSize: '0.95rem', color: 'var(--ink)' }}>
                {summary.summary_text}
              </p>
            </div>
          ) : (
            <div className="portal-empty">
              Your summary is still being generated and will appear here shortly.
            </div>
          )}

          {summary.medication_schedule?.length > 0 && (
            <>
              <h2 style={{ fontSize: '1rem', margin: '1.75rem 0 0.75rem' }}>Medication schedule</h2>
              {summary.medication_schedule.map((item, i) => (
                <div className="portal-card" key={i}>
                  <p className="portal-card__title">{item.drug || item.name}</p>
                  <p className="portal-card__meta">
                    {[item.dosage, item.frequency, item.duration_days ? `${item.duration_days} days` : null]
                      .filter(Boolean)
                      .join(' · ')}
                  </p>
                </div>
              ))}
            </>
          )}
        </>
      )}

      <div style={{ marginTop: '1.5rem' }}>
        <Link className="portal-button" to="/patient">Back to appointments</Link>
      </div>
    </div>
  )
}