/**
 * Login page. Split-shell layout: brand/context panel with the vital-line
 * signature element on the left, the actual form on the right. On
 * success, redirects to the person's portal home based on their role.
 */
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import '../styles/theme.css'

const ROLE_HOME = {
  patient: '/patient',
  doctor: '/doctor',
  admin: '/admin',
}

function VitalLine() {
  return (
    <svg className="vital-line" viewBox="0 0 400 48" preserveAspectRatio="none" aria-hidden="true">
      <path
        className="vital-line__path"
        d="M0,24 L120,24 L140,8 L160,40 L180,24 L400,24"
      />
    </svg>
  )
}

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const user = await login(email, password)
      navigate(ROLE_HOME[user.role] || '/', { replace: true })
    } catch (err) {
      const detail = err?.response?.data?.detail
      setError(detail || 'Could not sign in. Check your email and password.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-shell__brand">
        <div className="auth-shell__brand-title">
          Healthcare Appointment &amp; Follow-up Manager
        </div>
        <div>
          <VitalLine />
          <p className="auth-shell__brand-copy">
            One place to book visits, share symptoms ahead of time, and keep
            up with follow-up care - for patients, doctors, and clinic staff.
          </p>
        </div>
      </div>

      <div className="auth-shell__form-side">
        <div className="auth-card">
          <div className="auth-card__eyebrow">Sign in</div>
          <h1 className="auth-card__title">Welcome back</h1>

          {error && <div className="auth-error" role="alert">{error}</div>}

          <form onSubmit={handleSubmit} noValidate>
            <div className="auth-field">
              <label htmlFor="email">Email</label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="auth-field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <button className="auth-submit" type="submit" disabled={submitting}>
              {submitting ? 'Signing in...' : 'Sign in'}
            </button>
          </form>

          <div className="auth-switch">
            New here? <Link to="/register">Create an account</Link>
          </div>
        </div>
      </div>
    </div>
  )
}
