import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'
import ProtectedRoute from '../ProtectedRoute'
import { useAuth } from '../../context/AuthContext'

vi.mock('../../context/AuthContext', () => ({
  useAuth: vi.fn(),
}))

function renderWithRoute(initialPath, allowedRoles) {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/login" element={<div>Login Page</div>} />
        <Route path="/patient" element={<div>Patient Home</div>} />
        <Route path="/doctor" element={<div>Doctor Home</div>} />
        <Route
          path="/protected"
          element={
            <ProtectedRoute allowedRoles={allowedRoles}>
              <div>Protected Content</div>
            </ProtectedRoute>
          }
        />
      </Routes>
    </MemoryRouter>
  )
}

describe('ProtectedRoute', () => {
  it('renders nothing while loading', () => {
    useAuth.mockReturnValue({ user: null, loading: true })
    const { container } = renderWithRoute('/protected')
    expect(container.textContent).toBe('')
  })

  it('redirects to /login when there is no user', () => {
    useAuth.mockReturnValue({ user: null, loading: false })
    renderWithRoute('/protected')
    expect(screen.getByText('Login Page')).toBeInTheDocument()
  })

  it('renders children when the user role is allowed', () => {
    useAuth.mockReturnValue({ user: { role: 'patient' }, loading: false })
    renderWithRoute('/protected', ['patient'])
    expect(screen.getByText('Protected Content')).toBeInTheDocument()
  })

  it('redirects to the role home when role is not allowed', () => {
    useAuth.mockReturnValue({ user: { role: 'doctor' }, loading: false })
    renderWithRoute('/protected', ['patient'])
    expect(screen.getByText('Doctor Home')).toBeInTheDocument()
  })

  it('renders children when no allowedRoles restriction is given', () => {
    useAuth.mockReturnValue({ user: { role: 'admin' }, loading: false })
    renderWithRoute('/protected')
    expect(screen.getByText('Protected Content')).toBeInTheDocument()
  })
})
