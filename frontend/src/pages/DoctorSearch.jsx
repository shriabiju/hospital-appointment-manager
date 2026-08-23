/**
 * Search/list doctors by specialisation. Each result links into the
 * booking flow for that doctor - the doctor object is passed via router
 * state so BookingForm doesn't need a second fetch (no GET /doctors/{id}
 * endpoint exists, only search/list).
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'

export default function DoctorSearch() {
  const [query, setQuery] = useState('')
  const [doctors, setDoctors] = useState(null)
  const [error, setError] = useState(null)

  function fetchDoctors(specialisation) {
    setError(null)
    api
      .get('/doctors', { params: specialisation ? { specialisation } : {} })
      .then((res) => setDoctors(res.data))
      .catch(() => setError('Could not load doctors. Please try again.'))
  }

  useEffect(() => {
    fetchDoctors()
  }, [])

  function handleSubmit(e) {
    e.preventDefault()
    fetchDoctors(query.trim() || undefined)
  }

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">Find a doctor</h1>
      <p className="portal-page__subtitle">Search by specialisation, or browse everyone.</p>

      <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.5rem' }}>
        <div className="auth-field" style={{ flex: 1, marginBottom: 0 }}>
          <input
            type="text"
            placeholder="e.g. Cardiology"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Specialisation"
          />
        </div>
        <button className="portal-button" type="submit">Search</button>
      </form>

      {error && <div className="auth-error" role="alert">{error}</div>}

      {doctors === null && !error && <div className="portal-loading">Loading doctors...</div>}

      {doctors !== null && doctors.length === 0 && (
        <div className="portal-empty">No doctors found for that specialisation.</div>
      )}

      {doctors?.map((doctor) => (
        <div className="portal-card" key={doctor.id}>
          <div className="portal-card__row">
            <div>
              <p className="portal-card__title">Dr. {doctor.name}</p>
              <p className="portal-card__meta">{doctor.specialisation} · {doctor.slot_duration_minutes} min visits</p>
            </div>
            <Link className="portal-button" to={`/patient/book/${doctor.id}`} state={{ doctor }}>
              Book
            </Link>
          </div>
        </div>
      ))}
    </div>
  )
}