/**
 * Registration page. Patients and doctors can self-register (a doctor
 * still needs an admin to attach a DoctorProfile with specialisation and
 * hours before they're bookable - this just creates the account). Admin
 * accounts are not self-serve and aren't offered here.
 */
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import '../styles/theme.css'

const ROLE_HOME = {
  patient: '/patient',
  doctor: '/doctor',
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

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('patient')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)

    if (password.length < 8) {
      setError('Password must be at least 8 characters.')
      return
    }

    setSubmitting(true)
    try {
      const user = await register({ name, email, password, role })
      navigate(ROLE_HOME[user.role] || '/', { replace: true })
    } catch (err) {
      const detail = err?.response?.data?.detail
      setError(detail || 'Could not create your account. Please try again.')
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
            Doctors: creating an account here gets you logged in - a clinic
            admin still needs to set your specialisation and availability
            before patients can book you.
          </p>
        </div>
      </div>

      <div className="auth-shell__form-side">
        <div className="auth-card">
          <div className="auth-card__eyebrow">Create account</div>
          <h1 className="auth-card__title">Get started</h1>

          {error && <div className="auth-error" role="alert">{error}</div>}

          <form onSubmit={handleSubmit} noValidate>
            <div className="auth-role-toggle" role="radiogroup" aria-label="Account type">
              <div
                className="auth-role-toggle__option"
                role="radio"
                aria-checked={role === 'patient'}
                tabIndex={0}
                data-active={role === 'patient'}
                onClick={() => setRole('patient')}
                onKeyDown={(e) => e.key === 'Enter' && setRole('patient')}
              >
                Patient
              </div>
              <div
                className="auth-role-toggle__option"
                role="radio"
                aria-checked={role === 'doctor'}
                tabIndex={0}
                data-active={role === 'doctor'}
                onClick={() => setRole('doctor')}
                onKeyDown={(e) => e.key === 'Enter' && setRole('doctor')}
              >
                Doctor
              </div>
            </div>

            <div className="auth-field">
              <label htmlFor="name">Full name</label>
              <input
                id="name"
                type="text"
                autoComplete="name"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>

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
                autoComplete="new-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <button className="auth-submit" type="submit" disabled={submitting}>
              {submitting ? 'Creating account...' : 'Create account'}
            </button>
          </form>

          <div className="auth-switch">
            Already have an account? <Link to="/login">Sign in</Link>
          </div>
        </div>
      </div>
    </div>
  )
}
