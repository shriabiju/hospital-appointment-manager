/**
 * Doctor submits clinical notes + a structured prescription for a
 * completed visit. POST /api/visits/{id}/notes runs the LLM
 * patient-friendly summary, schedules medication reminders, and marks
 * the appointment completed - so on success we just show the result and
 * link back to the doctor's dashboard rather than re-fetching anything.
 */
import { useState } from 'react'
import { useParams, useLocation, Link } from 'react-router-dom'
import api from '../services/api'

const EMPTY_ITEM = { drug: '', dosage: '', frequency: '', duration_days: '' }

export default function PostVisitNotesForm() {
  const { id: appointmentId } = useParams()
  const location = useLocation()
  const appointment = location.state?.appointment

  const [doctorNotes, setDoctorNotes] = useState('')
  const [prescription, setPrescription] = useState([{ ...EMPTY_ITEM }])
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  function updateItem(index, field, value) {
    setPrescription((items) =>
      items.map((item, i) => (i === index ? { ...item, [field]: value } : item))
    )
  }

  function addItem() {
    setPrescription((items) => [...items, { ...EMPTY_ITEM }])
  }

  function removeItem(index) {
    setPrescription((items) => items.filter((_, i) => i !== index))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)

    // Drop any prescription rows the doctor started but left blank, and
    // coerce duration_days to a number since the input gives us a string.
    const cleanedPrescription = prescription
      .filter((item) => item.drug.trim())
      .map((item) => ({
        drug: item.drug.trim(),
        dosage: item.dosage.trim(),
        frequency: item.frequency.trim(),
        duration_days: parseInt(item.duration_days, 10) || 0,
      }))

    try {
      const res = await api.post(`/visits/${appointmentId}/notes`, {
        doctor_notes: doctorNotes,
        prescription: cleanedPrescription,
      })
      setResult(res.data)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not save the visit notes. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  if (result) {
    return (
      <div className="portal-page">
        <h1 className="portal-page__title">Visit completed</h1>
        <p className="portal-page__subtitle">
          Notes saved{appointment ? ` for ${appointment.patient_name}` : ''}. The patient-facing
          summary and medication reminders have been generated.
        </p>

        <div className="portal-card">
          <p className="portal-card__title">Patient summary status</p>
          {result.llm_status === 'success' ? (
            <p className="portal-card__meta">{result.summary_text}</p>
          ) : (
            <p className="portal-card__meta">
              The AI summary is still processing and will retry automatically - the visit and
              prescription are already saved.
            </p>
          )}
        </div>

        <Link className="portal-button" to="/doctor" style={{ marginTop: '1rem', display: 'inline-block' }}>
          Back to dashboard
        </Link>
      </div>
    )
  }

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">
        Post-visit notes{appointment ? ` — ${appointment.patient_name}` : ''}
      </h1>
      <p className="portal-page__subtitle">
        These notes are converted into a plain-language summary for the patient.
      </p>

      {error && <div className="auth-error" role="alert">{error}</div>}

      <form onSubmit={handleSubmit}>
        <div className="auth-field">
          <label htmlFor="doctor-notes">Clinical notes</label>
          <textarea
            id="doctor-notes"
            required
            rows={6}
            value={doctorNotes}
            onChange={(e) => setDoctorNotes(e.target.value)}
            style={{
              width: '100%', padding: '0.65rem 0.75rem', border: '1px solid var(--mist)',
              borderRadius: '6px', fontFamily: 'var(--font-body)', fontSize: '0.95rem',
              background: 'white', color: 'var(--ink)', resize: 'vertical',
            }}
          />
        </div>

        <p className="portal-card__title" style={{ marginTop: '1.5rem' }}>Prescription</p>
        {prescription.map((item, index) => (
          <div
            key={index}
            className="portal-card"
            style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr 1fr 0.8fr auto', gap: '0.6rem', alignItems: 'end' }}
          >
            <div className="auth-field" style={{ marginBottom: 0 }}>
              <label>Drug</label>
              <input value={item.drug} onChange={(e) => updateItem(index, 'drug', e.target.value)} placeholder="e.g. Amoxicillin" />
            </div>
            <div className="auth-field" style={{ marginBottom: 0 }}>
              <label>Dosage</label>
              <input value={item.dosage} onChange={(e) => updateItem(index, 'dosage', e.target.value)} placeholder="e.g. 500mg" />
            </div>
            <div className="auth-field" style={{ marginBottom: 0 }}>
              <label>Frequency</label>
              <input value={item.frequency} onChange={(e) => updateItem(index, 'frequency', e.target.value)} placeholder="e.g. twice daily" />
            </div>
            <div className="auth-field" style={{ marginBottom: 0 }}>
              <label>Days</label>
              <input
                type="number"
                min="1"
                value={item.duration_days}
                onChange={(e) => updateItem(index, 'duration_days', e.target.value)}
              />
            </div>
            {prescription.length > 1 && (
              <button
                type="button"
                className="portal-button portal-button--danger"
                onClick={() => removeItem(index)}
              >
                Remove
              </button>
            )}
          </div>
        ))}

        <button type="button" className="portal-button" onClick={addItem} style={{ marginBottom: '1.5rem' }}>
          + Add medication
        </button>

        <div>
          <button className="auth-submit" type="submit" disabled={submitting} style={{ maxWidth: '260px' }}>
            {submitting ? 'Saving...' : 'Complete visit'}
          </button>
        </div>
      </form>
    </div>
  )
}