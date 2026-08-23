import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Routes, Route } from 'react-router-dom'
import Navbar from '../Navbar'
import { useAuth } from '../../context/AuthContext'

vi.mock('../../context/AuthContext', () => ({
  useAuth: vi.fn(),
}))

function renderNavbar(path = '/patient') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="*" element={<Navbar />} />
      </Routes>
    </MemoryRouter>
  )
}

beforeEach(() => vi.clearAllMocks())

describe('Navbar', () => {
  it('renders nothing when there is no user', () => {
    useAuth.mockReturnValue({ user: null, logout: vi.fn() })
    const { container } = renderNavbar()
    expect(container.textContent).toBe('')
  })

  it('shows patient-specific links for a patient', () => {
    useAuth.mockReturnValue({ user: { name: 'Pat Test', role: 'patient' }, logout: vi.fn() })
    renderNavbar('/patient')
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Find a doctor')).toBeInTheDocument()
    expect(screen.getByText('Reminders')).toBeInTheDocument()
    expect(screen.getByText('Pat Test')).toBeInTheDocument()
  })

  it('shows only Dashboard for a doctor', () => {
    useAuth.mockReturnValue({ user: { name: 'Dr. Test', role: 'doctor' }, logout: vi.fn() })
    renderNavbar('/doctor')
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.queryByText('Find a doctor')).not.toBeInTheDocument()
  })

  it('marks the current page link as active', () => {
    useAuth.mockReturnValue({ user: { name: 'Pat Test', role: 'patient' }, logout: vi.fn() })
    renderNavbar('/patient/search')
    expect(screen.getByText('Find a doctor')).toHaveAttribute('data-active', 'true')
    expect(screen.getByText('Dashboard')).toHaveAttribute('data-active', 'false')
  })

  it('calls logout and redirects to /login on click', async () => {
    const mockLogout = vi.fn()
    useAuth.mockReturnValue({ user: { name: 'Pat Test', role: 'patient' }, logout: mockLogout })
    const user = userEvent.setup()

    render(
      <MemoryRouter initialEntries={['/patient']}>
        <Routes>
          <Route path="/patient" element={<Navbar />} />
          <Route path="/login" element={<div>Login Page</div>} />
        </Routes>
      </MemoryRouter>
    )

    await user.click(screen.getByText('Log out'))
    expect(mockLogout).toHaveBeenCalled()
    expect(screen.getByText('Login Page')).toBeInTheDocument()
  })
})
