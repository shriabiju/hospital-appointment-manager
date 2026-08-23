/**
 * Role-aware top nav. Link sets differ by role; highlights the active
 * link based on the current path. Logout clears auth state and returns
 * to /login.
 */
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const LINKS_BY_ROLE = {
  patient: [
    { to: '/patient', label: 'Dashboard' },
    { to: '/patient/search', label: 'Find a doctor' },
    { to: '/patient/reminders', label: 'Reminders' },
  ],
  doctor: [
    { to: '/doctor', label: 'Dashboard' },
  ],
  admin: [
    { to: '/admin', label: 'Dashboard' },
    { to: '/admin/doctors', label: 'Doctors' },
    { to: '/admin/calibration', label: 'Calibration' },
  ],
}

export default function Navbar() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  if (!user) return null

  const links = LINKS_BY_ROLE[user.role] || []

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <nav className="portal-navbar">
      <Link to={links[0]?.to || '/'} className="portal-navbar__brand">
        Healthcare Manager
      </Link>

      <div className="portal-navbar__links">
        {links.map((link) => (
          <Link
            key={link.to}
            to={link.to}
            className="portal-navbar__link"
            data-active={location.pathname === link.to}
          >
            {link.label}
          </Link>
        ))}
      </div>

      <div className="portal-navbar__right">
        <span className="portal-navbar__user">{user.name}</span>
        <button className="portal-navbar__logout" onClick={handleLogout}>
          Log out
        </button>
      </div>
    </nav>
  )
}