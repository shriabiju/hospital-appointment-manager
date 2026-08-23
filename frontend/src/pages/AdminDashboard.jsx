/**
 * Admin portal home: a simple hub linking into the three admin
 * workflows (doctor management, leave, calibration). Admins don't have
 * a personal appointment list (the backend explicitly rejects
 * GET /api/appointments for the admin role), so this page shows a
 * doctor-count summary pulled from the public doctor search endpoint
 * rather than trying to render appointment data.
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'

export default function AdminDashboard() {
  const [doctorCount, setDoctorCount] = useState(null)

  useEffect(() => {
    api
      .get('/doctors')
      .then((res) => setDoctorCount(res.data.length))
      .catch(() => setDoctorCount(null))
  }, [])

  return (
    <div className="portal-page">
      <h1 className="portal-page__title">Admin</h1>
      <p className="portal-page__subtitle">
        {doctorCount === null ? 'Manage the clinic.' : `${doctorCount} doctor profile${doctorCount === 1 ? '' : 's'} on the platform.`}
      </p>

      <Link to="/admin/doctors" style={{ textDecoration: 'none', color: 'inherit', display: 'block' }}>
        <div className="portal-card">
          <p className="portal-card__title">Doctor management</p>
          <p className="portal-card__meta">
            Create doctor profiles, set specialisation and working hours, and manage leave days.
          </p>
        </div>
      </Link>

      <Link to="/admin/calibration" style={{ textDecoration: 'none', color: 'inherit', display: 'block' }}>
        <div className="portal-card">
          <p className="portal-card__title">AI calibration</p>
          <p className="portal-card__meta">
            Agreement rate between the AI's urgency predictions and doctor confirmations, and any
            categories flagged for drift.
          </p>
        </div>
      </Link>
    </div>
  )
}