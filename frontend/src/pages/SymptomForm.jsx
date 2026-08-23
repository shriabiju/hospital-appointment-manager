/**
 * Booking flow step 2: describe symptoms before confirming. Submitting
 * triggers the backend's LLM pre-visit summary (RAG-enriched) and triage
 * check. Shows the AI's read on urgency, then lets the patient confirm
 * the booking. If the AI call failed, booking still proceeds - the
 * backend retries the summary in the background.
 */
import { useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import api from '../services/api'

function formatTime(isoString) {
  return new Date(isoString).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })
}

export default function SymptomForm() {
  const { id: appointmentId } = useParams()
  const navigate = useNavigate()

  const [symptoms, setSymptoms] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState(null)
  const [summary, setSummary] = useState(null)

  const [confirming, setConfirming] = useState(false)
  const [confirmError, setConfirmError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    setSubmitError(null)
    setSubmitting(true)
    try {
      const res = await api.post(`/appointments/${appointmentId}/symptoms`, { raw_symptoms: symptoms })
      setSummary(res.data)
    } catch (err) {
      setSubmitError(err?.response?.data?.detail || 'Could not submit your symptoms. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleConfirm() {
    setConfirmError(null)
    setConfirming(true)
    try {
      await api.post(`/appointments/${appointmentId}/confirm`)
      navigate('/patient', { replace: true })
    } catch (err) {
      setConfirmError(err?.response?.data?.detail || 'Could not confirm your appointment. Please try again.')
    } finally {
      setConfirming(false)
    }
  }

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">Tell us what's going on</h1>
      <p className="portal-page__subtitle">
        A quick description helps your doctor prepare before your visit.
      </p>

      {!summary && (
        <>
          {submitError && <div className="auth-error" role="alert">{submitError}</div>}
          <form onSubmit={handleSubmit}>
            <div className="auth-field">
              <label htmlFor="symptoms">Symptoms</label>
              <textarea
                id="symptoms"
                rows={5}
                required
                value={symptoms}
                onChange={(e) => setSymptoms(e.target.value)}
                style={{
                  width: '100%', padding: '0.65rem 0.75rem', border: '1px solid var(--mist)',
                  borderRadius: '6px', fontFamily: 'var(--font-body)', fontSize: '0.95rem',
                }}
              />
            </div>
            <button className="portal-button" type="submit" disabled={submitting || !symptoms.trim()}>
              {submitting ? 'Submitting...' : 'Submit'}
            </button>
          </form>
        </>
      )}

      {summary && (
        <div>
          {summary.llm_status === 'success' ? (
            <div className="portal-card">
              <div className="portal-card__row" style={{ marginBottom: '0.5rem' }}>
                <p className="portal-card__title">AI pre-visit summary</p>
                <span className={`urgency-badge urgency-badge--${summary.urgency_level?.toLowerCase()}`}>
                  {summary.urgency_level}
                </span>
              </div>
              {summary.chief_complaint && (
                <p className="portal-card__meta">{summary.chief_complaint}</p>
              )}
              {summary.suggested_questions?.length > 0 && (
                <ul style={{ fontSize: '0.88rem', color: '#4a5a54', marginTop: '0.6rem' }}>
                  {summary.suggested_questions.map((q, i) => <li key={i}>{q}</li>)}
                </ul>
              )}
            </div>
          ) : (
            <div className="portal-empty">
              Your symptoms were saved. The AI summary is still processing - your doctor
              will see it before your visit either way.
            </div>
          )}

          {summary.triage_triggered && (
            <div className="portal-card" style={{ borderColor: 'var(--coral)' }}>
              <p className="portal-card__title">Your doctor has been notified right away</p>
              <p className="portal-card__meta">
                Your symptoms were flagged as high urgency.
                {summary.earlier_slot_suggestion && (
                  <> An earlier slot is open at {formatTime(summary.earlier_slot_suggestion)} if you'd rather come in sooner - contact the clinic to switch.</>
                )}
              </p>
            </div>
          )}

          {confirmError && <div className="auth-error" role="alert">{confirmError}</div>}

          <div style={{ marginTop: '1.25rem', display: 'flex', gap: '0.75rem' }}>
            <button className="portal-button" onClick={handleConfirm} disabled={confirming}>
              {confirming ? 'Confirming...' : 'Confirm appointment'}
            </button>
            <Link className="portal-button portal-button--danger" to="/patient">
              Cancel
            </Link>
          </div>
        </div>
      )}
    </div>
  )
}