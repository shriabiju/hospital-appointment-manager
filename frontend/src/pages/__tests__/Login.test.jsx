import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Routes, Route } from 'react-router-dom'
import Login from '../Login'
import { useAuth } from '../../context/AuthContext'

vi.mock('../../context/AuthContext', () => ({
  useAuth: vi.fn(),
}))

function renderLogin() {
  return render(
    <MemoryRouter initialEntries={['/login']}>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<div>Register Page</div>} />
        <Route path="/patient" element={<div>Patient Home</div>} />
        <Route path="/doctor" element={<div>Doctor Home</div>} />
      </Routes>
    </MemoryRouter>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('Login page', () => {
  it('renders email and password fields and a submit button', () => {
    useAuth.mockReturnValue({ login: vi.fn() })
    renderLogin()
    expect(screen.getByLabelText('Email')).toBeInTheDocument()
    expect(screen.getByLabelText('Password')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument()
  })

  it('submits the form and navigates to the patient home on success', async () => {
    const mockLogin = vi.fn().mockResolvedValue({ role: 'patient' })
    useAuth.mockReturnValue({ login: mockLogin })

    const user = userEvent.setup()
    renderLogin()

    await user.type(screen.getByLabelText('Email'), 'patient@test.com')
    await user.type(screen.getByLabelText('Password'), 'testpass123')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => expect(mockLogin).toHaveBeenCalledWith('patient@test.com', 'testpass123'))
    await waitFor(() => expect(screen.getByText('Patient Home')).toBeInTheDocument())
  })

  it('navigates to doctor home when the logged-in user is a doctor', async () => {
    const mockLogin = vi.fn().mockResolvedValue({ role: 'doctor' })
    useAuth.mockReturnValue({ login: mockLogin })

    const user = userEvent.setup()
    renderLogin()
    await user.type(screen.getByLabelText('Email'), 'doc@test.com')
    await user.type(screen.getByLabelText('Password'), 'testpass123')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => expect(screen.getByText('Doctor Home')).toBeInTheDocument())
  })

  it('shows the backend error message on failed login and does not navigate', async () => {
    const mockLogin = vi.fn().mockRejectedValue({
      response: { data: { detail: 'Incorrect email or password' } },
    })
    useAuth.mockReturnValue({ login: mockLogin })

    const user = userEvent.setup()
    renderLogin()
    await user.type(screen.getByLabelText('Email'), 'wrong@test.com')
    await user.type(screen.getByLabelText('Password'), 'wrongpass')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Incorrect email or password'))
    expect(screen.getByLabelText('Email')).toBeInTheDocument() // still on login page
  })

  it('shows a generic error message when the backend gives no detail', async () => {
    const mockLogin = vi.fn().mockRejectedValue(new Error('network error'))
    useAuth.mockReturnValue({ login: mockLogin })

    const user = userEvent.setup()
    renderLogin()
    await user.type(screen.getByLabelText('Email'), 'x@test.com')
    await user.type(screen.getByLabelText('Password'), 'x')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/could not sign in/i))
  })

  it('disables the submit button while submitting', async () => {
    let resolveLogin
    const mockLogin = vi.fn(() => new Promise((res) => { resolveLogin = res }))
    useAuth.mockReturnValue({ login: mockLogin })

    const user = userEvent.setup()
    renderLogin()
    await user.type(screen.getByLabelText('Email'), 'x@test.com')
    await user.type(screen.getByLabelText('Password'), 'x')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    expect(screen.getByRole('button', { name: /signing in/i })).toBeDisabled()
    resolveLogin({ role: 'patient' })
  })

  it('has a link to the register page', () => {
    useAuth.mockReturnValue({ login: vi.fn() })
    renderLogin()
    expect(screen.getByText('Create an account').closest('a')).toHaveAttribute('href', '/register')
  })
})
