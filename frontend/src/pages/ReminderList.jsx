/**
 * Patient's medication reminders (GET /api/reminders). Each pending/sent
 * reminder can be marked taken or missed (POST /{id}/respond), which
 * feeds the adherence loop server-side. Grouped by drug so a multi-day
 * course reads as one block rather than a flat list of doses.
 */
import { useEffect, useState } from 'react'
import api from '../services/api'

const RESPONDABLE = ['pending', 'sent']

const STATUS_STYLE = {
  pending: { background: '#fff4e0', color: '#9a6d1f' },
  sent: { background: '#fff4e0', color: '#9a6d1f' },
  taken: { background: '#e4f3ec', color: '#175c39' },
  missed: { background: '#fbecec', color: '#a83c3c' },
}

function formatTime(isoString) {
  return new Date(isoString).toLocaleString(undefined, {
    weekday: 'short', month: 'short', day: 'numeric',
    hour: 'numeric', minute: '2-digit',
  })
}

function StatusBadge({ status }) {
  return (
    <span className="status-badge" style={STATUS_STYLE[status] || {}}>
      {status}
    </span>
  )
}

export default function ReminderList() {
  const [reminders, setReminders] = useState(null)
  const [error, setError] = useState(null)
  const [respondingId, setRespondingId] = useState(null)

  useEffect(() => {
    loadReminders()
  }, [])

  function loadReminders() {
    api
      .get('/reminders')
      .then((res) => setReminders(res.data))
      .catch(() => setError('Could not load your reminders. Please try again.'))
  }

  async function respond(reminderId, taken) {
    setRespondingId(reminderId)
    try {
      const res = await api.post(`/reminders/${reminderId}/respond`, { taken })
      setReminders((current) =>
        current.map((r) => (r.id === reminderId ? res.data : r))
      )
    } catch {
      setError('Could not save your response. Please try again.')
    } finally {
      setRespondingId(null)
    }
  }

  const sorted = [...(reminders || [])].sort(
    (a, b) => new Date(a.scheduled_time) - new Date(b.scheduled_time)
  )
  const due = sorted.filter((r) => RESPONDABLE.includes(r.status))
  const history = sorted.filter((r) => !RESPONDABLE.includes(r.status))

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">Medication reminders</h1>
      <p className="portal-page__subtitle">Confirm each dose so we can track your adherence.</p>

      {error && <div className="auth-error" role="alert">{error}</div>}

      {reminders === null && !error && <div className="portal-loading">Loading your reminders...</div>}

      {reminders !== null && (
        <>
          {due.length === 0 ? (
            <div className="portal-empty">No reminders waiting on a response.</div>
          ) : (
            due.map((r) => (
              <div className="portal-card" key={r.id}>
                <div className="portal-card__row">
                  <div>
                    <p className="portal-card__title">{r.drug_name}</p>
                    <p className="portal-card__meta">{formatTime(r.scheduled_time)}</p>
                  </div>
                  <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                    <button
                      className="portal-button"
                      disabled={respondingId === r.id}
                      onClick={() => respond(r.id, true)}
                    >
                      Taken
                    </button>
                    <button
                      className="portal-button portal-button--danger"
                      disabled={respondingId === r.id}
                      onClick={() => respond(r.id, false)}
                    >
                      Missed
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}

          {history.length > 0 && (
            <>
              <h2 style={{ fontSize: '1rem', margin: '1.75rem 0 0.75rem' }}>History</h2>
              {history.map((r) => (
                <div className="portal-card" key={r.id}>
                  <div className="portal-card__row">
                    <div>
                      <p className="portal-card__title">{r.drug_name}</p>
                      <p className="portal-card__meta">{formatTime(r.scheduled_time)}</p>
                    </div>
                    <StatusBadge status={r.status} />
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