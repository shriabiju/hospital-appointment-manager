/**
 * Wraps a route: redirects to /login if unauthenticated, or to the
 * person's own portal home if their role doesn't match what the route
 * requires (rather than a raw 403 page).
 */
import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const ROLE_HOME = {
  patient: '/patient',
  doctor: '/doctor',
  admin: '/admin',
}

export default function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth()

  if (loading) {
    return null
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={ROLE_HOME[user.role] || '/login'} replace />
  }

  return children
}
