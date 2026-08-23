/**
 * Admin: the AI accountability dashboard (GET /api/admin/calibration).
 * Shows agreement rate between the AI's predicted urgency and what the
 * doctor confirmed, grouped by urgency level (the closest proxy to a
 * symptom category this project has - see schemas/calibration.py), plus
 * any categories flagged for review after dropping below the
 * agreement-rate threshold server-side.
 */
import { useEffect, useState } from 'react'
import api from '../services/api'

function formatDateTime(isoString) {
  return new Date(isoString).toLocaleString(undefined, {
    month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
  })
}

function agreementColor(rate) {
  if (rate >= 0.85) return { background: '#e4f3ec', color: '#175c39' }
  if (rate >= 0.7) return { background: '#fff4e0', color: '#9a6d1f' }
  return { background: '#fbecec', color: '#a83c3c' }
}

export default function CalibrationDashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api
      .get('/admin/calibration')
      .then((res) => setData(res.data))
      .catch(() => setError('Could not load the calibration dashboard. Please try again.'))
  }, [])

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">AI calibration</h1>
      <p className="portal-page__subtitle">
        How often doctors agree with the AI's urgency prediction, by predicted level.
      </p>

      {error && <div className="auth-error" role="alert">{error}</div>}

      {data === null && !error && <div className="portal-loading">Loading calibration data...</div>}

      {data !== null && (
        <>
          {data.stats.length === 0 ? (
            <div className="portal-empty">No confirmed urgency predictions yet.</div>
          ) : (
            data.stats.map((stat) => (
              <div className="portal-card" key={stat.category}>
                <div className="portal-card__row">
                  <div>
                    <p className="portal-card__title">{stat.category}</p>
                    <p className="portal-card__meta">{stat.sample_size} confirmed prediction{stat.sample_size === 1 ? '' : 's'}</p>
                  </div>
                  <span className="status-badge" style={agreementColor(stat.agreement_rate)}>
                    {Math.round(stat.agreement_rate * 100)}% agreement
                  </span>
                </div>
              </div>
            ))
          )}

          <h2 style={{ fontSize: '1rem', margin: '1.75rem 0 0.75rem' }}>Flagged for review</h2>
          {data.flags.length === 0 ? (
            <div className="portal-empty">No categories currently flagged for drift.</div>
          ) : (
            data.flags.map((flag) => (
              <div className="portal-card" key={flag.id}>
                <div className="portal-card__row">
                  <div>
                    <p className="portal-card__title">{flag.symptom_category}</p>
                    <p className="portal-card__meta">
                      Flagged {formatDateTime(flag.flagged_at)} · {flag.sample_size} samples
                    </p>
                  </div>
                  <span className="status-badge" style={agreementColor(flag.agreement_rate)}>
                    {Math.round(flag.agreement_rate * 100)}%
                  </span>
                </div>
              </div>
            ))
          )}
        </>
      )}
    </div>
  )
}