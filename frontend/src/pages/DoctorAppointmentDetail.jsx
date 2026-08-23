/**
 * Doctor's view of a single appointment: patient info (from route
 * state), the AI pre-visit summary, and the urgency calibration control
 * (confirm/override the AI's prediction - the accountability loop).
 * Links onward to PostVisitNotesForm to complete the visit.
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

export default function DoctorAppointmentDetail() {
  const { id: appointmentId } = useParams()
  const location = useLocation()
  const appointment = location.state?.appointment

  const [summary, setSummary] = useState(null)
  const [summaryError, setSummaryError] = useState(null)

  const [confirmedUrgency, setConfirmedUrgency] = useState('')
  const [calibrating, setCalibrating] = useState(false)
  const [calibrationResult, setCalibrationResult] = useState(null)
  const [calibrationError, setCalibrationError] = useState(null)

  useEffect(() => {
    api
      .get(`/visits/${appointmentId}/pre-visit-summary`)
      .then((res) => setSummary(res.data))
      .catch((err) => {
        if (err?.response?.status === 404) {
          setSummary(null) // patient hasn't submitted symptoms - not an error state
        } else {
          setSummaryError('Could not load the pre-visit summary.')
        }
      })
  }, [appointmentId])

  async function handleCalibrate(e) {
    e.preventDefault()
    setCalibrationError(null)
    setCalibrating(true)
    try {
      const res = await api.post(`/visits/${appointmentId}/confirm-urgency`, {
        confirmed_urgency: confirmedUrgency,
      })
      setCalibrationResult(res.data)
    } catch (err) {
      setCalibrationError(err?.response?.data?.detail || 'Could not save your urgency confirmation.')
    } finally {
      setCalibrating(false)
    }
  }

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">
        {appointment ? appointment.patient_name : 'Appointment'}
      </h1>
      {appointment && (
        <p className="portal-page__subtitle">{formatSlot(appointment.slot_start)}</p>
      )}

      {summaryError && <div className="auth-error" role="alert">{summaryError}</div>}

      {summary && (
        <div className="portal-card">
          <div className="portal-card__row" style={{ marginBottom: '0.5rem' }}>
            <p className="portal-card__title">AI pre-visit summary</p>
            {summary.urgency_level && (
              <span className={`urgency-badge urgency-badge--${summary.urgency_level.toLowerCase()}`}>
                {summary.urgency_level}
              </span>
            )}
          </div>
          {summary.chief_complaint && <p className="portal-card__meta">{summary.chief_complaint}</p>}
          {summary.suggested_questions?.length > 0 && (
            <ul style={{ fontSize: '0.88rem', color: '#4a5a54', marginTop: '0.6rem' }}>
              {summary.suggested_questions.map((q, i) => <li key={i}>{q}</li>)}
            </ul>
          )}

          {summary.urgency_level && !calibrationResult && (
            <form onSubmit={handleCalibrate} style={{ marginTop: '1rem', display: 'flex', gap: '0.6rem', alignItems: 'flex-end' }}>
              <div className="auth-field" style={{ marginBottom: 0 }}>
                <label htmlFor="confirmed-urgency">Was the AI's urgency call right?</label>
                <select
                  id="confirmed-urgency"
                  required
                  value={confirmedUrgency}
                  onChange={(e) => setConfirmedUrgency(e.target.value)}
                >
                  <option value="" disabled>Select actual urgency</option>
                  <option value="Low">Low</option>
                  <option value="Medium">Medium</option>
                  <option value="High">High</option>
                </select>
              </div>
              <button className="portal-button" type="submit" disabled={calibrating || !confirmedUrgency}>
                {calibrating ? 'Saving...' : 'Confirm'}
              </button>
            </form>
          )}
          {calibrationError && <div className="auth-error" role="alert">{calibrationError}</div>}
          {calibrationResult && (
            <div className="portal-empty" style={{ marginTop: '1rem' }}>
              {calibrationResult.agreed
                ? 'Thanks - recorded as agreeing with the AI.'
                : `Thanks - recorded as a disagreement (AI said ${calibrationResult.predicted_urgency}, you said ${calibrationResult.doctor_confirmed_urgency}).`}
            </div>
          )}
        </div>
      )}

      {!summary && !summaryError && (
        <div className="portal-empty">The patient hasn't submitted a symptom form yet.</div>
      )}

      <div style={{ marginTop: '1.5rem' }}>
        <Link className="portal-button" to={`/doctor/appointments/${appointmentId}/notes`} state={{ appointment }}>
          Add post-visit notes
        </Link>
      </div>
    </div>
  )
}