import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AuthProvider, useAuth } from '../AuthContext'
import api from '../../services/api'

vi.mock('../../services/api')

function TestConsumer() {
  const { user, loading, login, register, logout } = useAuth()
  return (
    <div>
      <div data-testid="loading">{String(loading)}</div>
      <div data-testid="user">{user ? user.email : 'none'}</div>
      <button onClick={() => login('test@example.com', 'pass123')}>login</button>
      <button onClick={() => register({ email: 'new@example.com', password: 'pass123', name: 'New', role: 'patient' })}>register</button>
      <button onClick={() => logout()}>logout</button>
    </div>
  )
}

beforeEach(() => {
  localStorage.clear()
  vi.clearAllMocks()
})

describe('AuthContext', () => {
  it('starts with no user when no token is stored, loading resolves to false', async () => {
    render(<AuthProvider><TestConsumer /></AuthProvider>)
    await waitFor(() => expect(screen.getByTestId('loading').textContent).toBe('false'))
    expect(screen.getByTestId('user').textContent).toBe('none')
    expect(api.get).not.toHaveBeenCalled()
  })

  it('restores the user from /auth/me when a token exists in localStorage', async () => {
    localStorage.setItem('token', 'existing-token')
    api.get.mockResolvedValueOnce({ data: { email: 'restored@example.com', role: 'patient' } })

    render(<AuthProvider><TestConsumer /></AuthProvider>)

    await waitFor(() => expect(screen.getByTestId('user').textContent).toBe('restored@example.com'))
    expect(api.get).toHaveBeenCalledWith('/auth/me')
  })

  it('clears an invalid stored token if /auth/me rejects', async () => {
    localStorage.setItem('token', 'bad-token')
    api.get.mockRejectedValueOnce(new Error('401'))

    render(<AuthProvider><TestConsumer /></AuthProvider>)

    await waitFor(() => expect(screen.getByTestId('loading').textContent).toBe('false'))
    expect(screen.getByTestId('user').textContent).toBe('none')
    expect(localStorage.getItem('token')).toBeNull()
  })

  it('login stores the token and sets the user, using form-encoded body', async () => {
    api.post.mockResolvedValueOnce({
      data: { access_token: 'new-token-123', user: { email: 'test@example.com', role: 'patient' } },
    })

    const user = userEvent.setup()
    render(<AuthProvider><TestConsumer /></AuthProvider>)
    await waitFor(() => expect(screen.getByTestId('loading').textContent).toBe('false'))

    await act(async () => {
      await user.click(screen.getByText('login'))
    })

    expect(screen.getByTestId('user').textContent).toBe('test@example.com')
    expect(localStorage.getItem('token')).toBe('new-token-123')

    const [url, body, config] = api.post.mock.calls[0]
    expect(url).toBe('/auth/login')
    expect(body).toBeInstanceOf(URLSearchParams)
    expect(body.get('username')).toBe('test@example.com')
    expect(body.get('password')).toBe('pass123')
    expect(config.headers['Content-Type']).toBe('application/x-www-form-urlencoded')
  })

  it('register calls the register endpoint then logs in automatically', async () => {
    api.post
      .mockResolvedValueOnce({ data: { id: 'abc', email: 'new@example.com' } }) // register response
      .mockResolvedValueOnce({ data: { access_token: 'tok-456', user: { email: 'new@example.com', role: 'patient' } } }) // login response

    const user = userEvent.setup()
    render(<AuthProvider><TestConsumer /></AuthProvider>)
    await waitFor(() => expect(screen.getByTestId('loading').textContent).toBe('false'))

    await act(async () => {
      await user.click(screen.getByText('register'))
    })

    expect(api.post).toHaveBeenCalledTimes(2)
    expect(api.post.mock.calls[0][0]).toBe('/auth/register')
    expect(api.post.mock.calls[1][0]).toBe('/auth/login')
    expect(screen.getByTestId('user').textContent).toBe('new@example.com')
    expect(localStorage.getItem('token')).toBe('tok-456')
  })

  it('logout clears the user and the stored token', async () => {
    localStorage.setItem('token', 'existing-token')
    api.get.mockResolvedValueOnce({ data: { email: 'logout-test@example.com', role: 'patient' } })

    const user = userEvent.setup()
    render(<AuthProvider><TestConsumer /></AuthProvider>)
    await waitFor(() => expect(screen.getByTestId('user').textContent).toBe('logout-test@example.com'))

    await act(async () => {
      await user.click(screen.getByText('logout'))
    })

    expect(screen.getByTestId('user').textContent).toBe('none')
    expect(localStorage.getItem('token')).toBeNull()
  })
})
