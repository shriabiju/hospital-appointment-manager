/**
 * Admin: list existing doctor profiles, create a new one, and edit an
 * existing one's specialisation/hours/slot duration. Creating a profile
 * requires the user_id of an existing user with role=doctor (there's no
 * "list doctor-role users without a profile" endpoint, so the admin
 * enters the id directly - same assumption the backend schema makes).
 * Each row links into LeaveManagement for that doctor.
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'

const DAY_OPTIONS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']

function buildWorkingHours(days, start, end) {
  const hours = {}
  for (const day of days) {
    hours[day] = [start, end]
  }
  return hours
}

function summarizeHours(workingHours) {
  const days = Object.keys(workingHours || {})
  if (days.length === 0) return 'No working hours set'
  const [start, end] = workingHours[days[0]]
  return `${days.join(', ')} · ${start}–${end}`
}

function DoctorForm({ initial, onSubmit, onCancel, submitLabel }) {
  const [userId, setUserId] = useState(initial?.user_id || '')
  const [specialisation, setSpecialisation] = useState(initial?.specialisation || '')
  const [days, setDays] = useState(initial ? Object.keys(initial.working_hours || {}) : ['mon', 'tue', 'wed', 'thu', 'fri'])
  const [start, setStart] = useState(initial?.working_hours?.[Object.keys(initial.working_hours || {})[0]]?.[0] || '09:00')
  const [end, setEnd] = useState(initial?.working_hours?.[Object.keys(initial.working_hours || {})[0]]?.[1] || '17:00')
  const [slotDuration, setSlotDuration] = useState(initial?.slot_duration_minutes || 30)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  function toggleDay(day) {
    setDays((current) =>
      current.includes(day) ? current.filter((d) => d !== day) : [...current, day]
    )
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const payload = {
        specialisation,
        working_hours: buildWorkingHours(days, start, end),
        slot_duration_minutes: parseInt(slotDuration, 10),
      }
      if (!initial) payload.user_id = userId
      await onSubmit(payload)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not save this doctor profile.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="portal-card">
      {error && <div className="auth-error" role="alert">{error}</div>}

      {!initial && (
        <div className="auth-field">
          <label htmlFor="user-id">User ID (existing account, role=doctor)</label>
          <input id="user-id" required value={userId} onChange={(e) => setUserId(e.target.value)} placeholder="uuid" />
        </div>
      )}

      <div className="auth-field">
        <label htmlFor="specialisation">Specialisation</label>
        <input
          id="specialisation"
          required
          value={specialisation}
          onChange={(e) => setSpecialisation(e.target.value)}
          placeholder="e.g. Cardiology"
        />
      </div>

      <div className="auth-field">
        <label>Working days</label>
        <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
          {DAY_OPTIONS.map((day) => (
            <label
              key={day}
              className="auth-role-toggle__option"
              data-active={days.includes(day)}
              style={{ flex: '0 0 auto', padding: '0.4rem 0.7rem', cursor: 'pointer' }}
            >
              <input
                type="checkbox"
                checked={days.includes(day)}
                onChange={() => toggleDay(day)}
                style={{ display: 'none' }}
              />
              {day}
            </label>
          ))}
        </div>
      </div>

      <div style={{ display: 'flex', gap: '0.75rem' }}>
        <div className="auth-field" style={{ flex: 1 }}>
          <label htmlFor="start-time">Start time</label>
          <input id="start-time" type="time" value={start} onChange={(e) => setStart(e.target.value)} />
        </div>
        <div className="auth-field" style={{ flex: 1 }}>
          <label htmlFor="end-time">End time</label>
          <input id="end-time" type="time" value={end} onChange={(e) => setEnd(e.target.value)} />
        </div>
        <div className="auth-field" style={{ flex: 1 }}>
          <label htmlFor="slot-duration">Slot (minutes)</label>
          <input
            id="slot-duration"
            type="number"
            min="5"
            step="5"
            value={slotDuration}
            onChange={(e) => setSlotDuration(e.target.value)}
          />
        </div>
      </div>

      <div style={{ display: 'flex', gap: '0.6rem', marginTop: '0.5rem' }}>
        <button className="portal-button" type="submit" disabled={submitting}>
          {submitting ? 'Saving...' : submitLabel}
        </button>
        {onCancel && (
          <button type="button" className="portal-button portal-button--danger" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}

export default function DoctorManagement() {
  const [doctors, setDoctors] = useState(null)
  const [error, setError] = useState(null)
  const [showCreate, setShowCreate] = useState(false)
  const [editingId, setEditingId] = useState(null)

  useEffect(() => {
    loadDoctors()
  }, [])

  function loadDoctors() {
    api
      .get('/doctors')
      .then((res) => setDoctors(res.data))
      .catch(() => setError('Could not load doctors. Please try again.'))
  }

  async function handleCreate(payload) {
    await api.post('/admin/doctors', payload)
    setShowCreate(false)
    loadDoctors()
  }

  async function handleUpdate(doctorId, payload) {
    await api.put(`/admin/doctors/${doctorId}`, payload)
    setEditingId(null)
    loadDoctors()
  }

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">Doctors</h1>
      <p className="portal-page__subtitle">Manage doctor profiles, hours, and leave.</p>

      {error && <div className="auth-error" role="alert">{error}</div>}

      {!showCreate && (
        <button className="portal-button" onClick={() => setShowCreate(true)} style={{ marginBottom: '1rem' }}>
          + Add doctor profile
        </button>
      )}

      {showCreate && (
        <DoctorForm
          submitLabel="Create profile"
          onSubmit={handleCreate}
          onCancel={() => setShowCreate(false)}
        />
      )}

      {doctors === null && !error && <div className="portal-loading">Loading doctors...</div>}

      {doctors !== null && doctors.length === 0 && !showCreate && (
        <div className="portal-empty">No doctor profiles yet.</div>
      )}

      {doctors?.map((doc) =>
        editingId === doc.id ? (
          <DoctorForm
            key={doc.id}
            initial={doc}
            submitLabel="Save changes"
            onSubmit={(payload) => handleUpdate(doc.id, payload)}
            onCancel={() => setEditingId(null)}
          />
        ) : (
          <div className="portal-card" key={doc.id}>
            <div className="portal-card__row">
              <div>
                <p className="portal-card__title">Dr. {doc.name}</p>
                <p className="portal-card__meta">
                  {doc.specialisation} · {summarizeHours(doc.working_hours)} · {doc.slot_duration_minutes}min slots
                </p>
              </div>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button className="portal-button" onClick={() => setEditingId(doc.id)}>Edit</button>
                <Link
                  className="portal-button"
                  to={`/admin/doctors/${doc.id}/leave`}
                  state={{ doctor: doc }}
                >
                  Leave
                </Link>
              </div>
            </div>
          </div>
        )
      )}
    </div>
  )
}