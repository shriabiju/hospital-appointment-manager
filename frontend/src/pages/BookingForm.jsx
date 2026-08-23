/**
 * Booking flow step 1: pick a slot and hold it. On success, moves on to
 * the symptom form for that appointment (the hold is time-limited on the
 * backend, so the next step is submitting symptoms, not just sitting on
 * the dashboard).
 */
import { useState } from 'react'
import { useParams, useLocation, useNavigate, Link } from 'react-router-dom'
import SlotPicker from '../components/SlotPicker'
import api from '../services/api'

export default function BookingForm() {
  const { doctorId } = useParams()
  const location = useLocation()
  const navigate = useNavigate()
  const doctor = location.state?.doctor

  const [selectedSlot, setSelectedSlot] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  async function handleHold() {
    if (!selectedSlot) return
    setError(null)
    setSubmitting(true)
    try {
      const res = await api.post('/appointments/hold', {
        doctor_id: doctorId,
        slot_start: selectedSlot,
      })
      navigate(`/patient/appointments/${res.data.id}/symptoms`)
    } catch (err) {
      if (err?.response?.status === 409) {
        setError('That slot was just taken by someone else - please pick another.')
        setSelectedSlot(null)
      } else {
        setError(err?.response?.data?.detail || 'Could not hold this slot. Please try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">
        {doctor ? `Book with Dr. ${doctor.name}` : 'Book an appointment'}
      </h1>
      <p className="portal-page__subtitle">
        {doctor
          ? `${doctor.specialisation} · ${doctor.slot_duration_minutes} min visits`
          : (
            <>Choose a time below. (<Link to="/patient/search">Back to search</Link> if you want doctor details.)</>
          )}
      </p>

      {error && <div className="auth-error" role="alert">{error}</div>}

      <SlotPicker doctorId={doctorId} onSelectSlot={setSelectedSlot} selectedSlot={selectedSlot} />

      <div style={{ marginTop: '1.5rem' }}>
        <button
          className="portal-button"
          disabled={!selectedSlot || submitting}
          onClick={handleHold}
        >
          {submitting ? 'Holding slot...' : 'Continue'}
        </button>
      </div>
    </div>
  )
}