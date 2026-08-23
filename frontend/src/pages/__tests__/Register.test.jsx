import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Routes, Route } from 'react-router-dom'
import Register from '../Register'
import { useAuth } from '../../context/AuthContext'

vi.mock('../../context/AuthContext', () => ({
  useAuth: vi.fn(),
}))

function renderRegister() {
  return render(
    <MemoryRouter initialEntries={['/register']}>
      <Routes>
        <Route path="/register" element={<Register />} />
        <Route path="/login" element={<div>Login Page</div>} />
        <Route path="/patient" element={<div>Patient Home</div>} />
        <Route path="/doctor" element={<div>Doctor Home</div>} />
      </Routes>
    </MemoryRouter>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('Register page', () => {
  it('defaults to the Patient role selected', () => {
    useAuth.mockReturnValue({ register: vi.fn() })
    renderRegister()
    expect(screen.getByRole('radio', { name: 'Patient' })).toHaveAttribute('aria-checked', 'true')
    expect(screen.getByRole('radio', { name: 'Doctor' })).toHaveAttribute('aria-checked', 'false')
  })

  it('switches to Doctor role on click', async () => {
    useAuth.mockReturnValue({ register: vi.fn() })
    const user = userEvent.setup()
    renderRegister()

    await user.click(screen.getByRole('radio', { name: 'Doctor' }))
    expect(screen.getByRole('radio', { name: 'Doctor' })).toHaveAttribute('aria-checked', 'true')
    expect(screen.getByRole('radio', { name: 'Patient' })).toHaveAttribute('aria-checked', 'false')
  })

  it('rejects a short password before calling register', async () => {
    const mockRegister = vi.fn()
    useAuth.mockReturnValue({ register: mockRegister })
    const user = userEvent.setup()
    renderRegister()

    await user.type(screen.getByLabelText('Full name'), 'Test Patient')
    await user.type(screen.getByLabelText('Email'), 'test@test.com')
    await user.type(screen.getByLabelText('Password'), 'short')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    expect(screen.getByRole('alert')).toHaveTextContent(/at least 8 characters/i)
    expect(mockRegister).not.toHaveBeenCalled()
  })

  it('submits patient registration and navigates to patient home', async () => {
    const mockRegister = vi.fn().mockResolvedValue({ role: 'patient' })
    useAuth.mockReturnValue({ register: mockRegister })
    const user = userEvent.setup()
    renderRegister()

    await user.type(screen.getByLabelText('Full name'), 'New Patient')
    await user.type(screen.getByLabelText('Email'), 'newpatient@test.com')
    await user.type(screen.getByLabelText('Password'), 'testpass123')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(() => expect(mockRegister).toHaveBeenCalledWith({
      name: 'New Patient', email: 'newpatient@test.com', password: 'testpass123', role: 'patient',
    }))
    await waitFor(() => expect(screen.getByText('Patient Home')).toBeInTheDocument())
  })

  it('submits doctor registration with role=doctor and navigates to doctor home', async () => {
    const mockRegister = vi.fn().mockResolvedValue({ role: 'doctor' })
    useAuth.mockReturnValue({ register: mockRegister })
    const user = userEvent.setup()
    renderRegister()

    await user.click(screen.getByRole('radio', { name: 'Doctor' }))
    await user.type(screen.getByLabelText('Full name'), 'Dr. New')
    await user.type(screen.getByLabelText('Email'), 'drnew@test.com')
    await user.type(screen.getByLabelText('Password'), 'testpass123')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(() => expect(mockRegister).toHaveBeenCalledWith(expect.objectContaining({ role: 'doctor' })))
    await waitFor(() => expect(screen.getByText('Doctor Home')).toBeInTheDocument())
  })

  it('shows backend error (e.g. duplicate email) without navigating', async () => {
    const mockRegister = vi.fn().mockRejectedValue({
      response: { data: { detail: 'Email already registered' } },
    })
    useAuth.mockReturnValue({ register: mockRegister })
    const user = userEvent.setup()
    renderRegister()

    await user.type(screen.getByLabelText('Full name'), 'Dup User')
    await user.type(screen.getByLabelText('Email'), 'dup@test.com')
    await user.type(screen.getByLabelText('Password'), 'testpass123')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Email already registered'))
    expect(screen.getByLabelText('Full name')).toBeInTheDocument()
  })

  it('has a link back to the login page', () => {
    useAuth.mockReturnValue({ register: vi.fn() })
    renderRegister()
    expect(screen.getByText('Sign in').closest('a')).toHaveAttribute('href', '/login')
  })
})
