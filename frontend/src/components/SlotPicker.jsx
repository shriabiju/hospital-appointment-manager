/**
 * Shared component: date input + a grid of available time-slot buttons
 * for a given doctor. Calls onSelectSlot(isoString) when the person picks
 * one. Re-fetches whenever doctorId or the chosen date changes.
 */
import { useEffect, useState } from 'react'
import api from '../services/api'

function todayIso() {
  return new Date().toISOString().slice(0, 10)
}

function formatTime(isoString) {
  return new Date(isoString).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })
}

export default function SlotPicker({ doctorId, onSelectSlot, selectedSlot }) {
  const [date, setDate] = useState(todayIso())
  const [slots, setSlots] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!doctorId || !date) return
    setSlots(null)
    setError(null)
    api
      .get('/appointments/available-slots', { params: { doctor_id: doctorId, date } })
      .then((res) => setSlots(res.data.slots))
      .catch(() => setError('Could not load available slots for that date.'))
  }, [doctorId, date])

  return (
    <div>
      <div className="auth-field" style={{ maxWidth: '220px' }}>
        <label htmlFor="slot-date">Date</label>
        <input
          id="slot-date"
          type="date"
          min={todayIso()}
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
      </div>

      {error && <div className="auth-error" role="alert">{error}</div>}

      {slots === null && !error && <div className="portal-loading">Loading slots...</div>}

      {slots !== null && slots.length === 0 && (
        <div className="portal-empty">No available slots on this date. Try another day.</div>
      )}

      {slots && slots.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
          {slots.map((slot) => (
            <button
              type="button"
              key={slot}
              className="portal-button"
              data-active={slot === selectedSlot}
              style={slot === selectedSlot ? { background: 'var(--signal)', color: 'white' } : undefined}
              onClick={() => onSelectSlot(slot)}
            >
              {formatTime(slot)}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}