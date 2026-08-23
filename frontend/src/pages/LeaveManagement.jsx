/**
 * Admin: mark a leave day for one doctor (POST triggers the backend's
 * handle_doctor_leave - cancels affected confirmed appointments and
 * notifies patients) and view that doctor's existing leave days.
 * Doctor comes from route state (same pattern as DoctorSearch ->
 * BookingForm); falls back to a fetch-by-list if the page is opened
 * directly without state (e.g. a refresh).
 */
import { useEffect, useState } from 'react'
import { useParams, useLocation, Link } from 'react-router-dom'
import api from '../services/api'

function formatDate(dateString) {
  return new Date(`${dateString}T00:00:00`).toLocaleDateString(undefined, {
    weekday: 'short', month: 'short', day: 'numeric', year: 'numeric',
  })
}

export default function LeaveManagement() {
  const { doctorId } = useParams()
  const location = useLocation()

  const [doctor, setDoctor] = useState(location.state?.doctor || null)
  const [leaves, setLeaves] = useState(null)
  const [error, setError] = useState(null)

  const [leaveDate, setLeaveDate] = useState('')
  const [reason, setReason] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [notice, setNotice] = useState(null)

  useEffect(() => {
    if (!doctor) {
      api
        .get('/doctors')
        .then((res) => setDoctor(res.data.find((d) => d.id === doctorId) || null))
        .catch(() => setError('Could not load this doctor.'))
    }
  }, [doctorId, doctor])

  useEffect(() => {
    loadLeaves()
  }, [doctorId])

  function loadLeaves() {
    api
      .get(`/admin/doctors/${doctorId}/leaves`)
      .then((res) => setLeaves(res.data))
      .catch(() => setError('Could not load leave days. Please try again.'))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setNotice(null)
    setSubmitting(true)
    try {
      await api.post(`/admin/doctors/${doctorId}/leave`, {
        leave_date: leaveDate,
        reason: reason || null,
      })
      setNotice('Leave day recorded. Any affected patients have been notified and their bookings cancelled.')
      setLeaveDate('')
      setReason('')
      loadLeaves()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not save this leave day.')
    } finally {
      setSubmitting(false)
    }
  }

  const sortedLeaves = [...(leaves || [])].sort(
    (a, b) => new Date(a.leave_date) - new Date(b.leave_date)
  )

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">
        Leave{doctor ? ` — Dr. ${doctor.name}` : ''}
      </h1>
      <p className="portal-page__subtitle">
        Marking a day off automatically cancels any confirmed bookings that day and notifies the
        affected patients.
      </p>

      {error && <div className="auth-error" role="alert">{error}</div>}
      {notice && <div className="portal-empty" style={{ marginBottom: '1rem' }}>{notice}</div>}

      <form onSubmit={handleSubmit} className="portal-card">
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div className="auth-field" style={{ marginBottom: 0 }}>
            <label htmlFor="leave-date">Date</label>
            <input
              id="leave-date"
              type="date"
              required
              value={leaveDate}
              onChange={(e) => setLeaveDate(e.target.value)}
            />
          </div>
          <div className="auth-field" style={{ marginBottom: 0, flex: 1, minWidth: '200px' }}>
            <label htmlFor="leave-reason">Reason (optional)</label>
            <input
              id="leave-reason"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g. Conference"
            />
          </div>
          <button className="portal-button" type="submit" disabled={submitting || !leaveDate}>
            {submitting ? 'Saving...' : 'Mark leave day'}
          </button>
        </div>
      </form>

      <h2 style={{ fontSize: '1rem', margin: '1.75rem 0 0.75rem' }}>Upcoming & past leave days</h2>

      {leaves === null && !error && <div className="portal-loading">Loading leave days...</div>}

      {leaves !== null && sortedLeaves.length === 0 && (
        <div className="portal-empty">No leave days recorded for this doctor.</div>
      )}

      {sortedLeaves.map((leave) => (
        <div className="portal-card" key={leave.id}>
          <div className="portal-card__row">
            <div>
              <p className="portal-card__title">{formatDate(leave.leave_date)}</p>
              {leave.reason && <p className="portal-card__meta">{leave.reason}</p>}
            </div>
          </div>
        </div>
      ))}

      <div style={{ marginTop: '1.5rem' }}>
        <Link className="portal-button" to="/admin/doctors">Back to doctors</Link>
      </div>
    </div>
  )
}