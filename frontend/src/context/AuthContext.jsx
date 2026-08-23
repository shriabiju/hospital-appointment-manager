/**
 * Holds the current user + JWT (persisted in localStorage so a refresh
 * doesn't log the person out), exposes login/register/logout, and the
 * role used by ProtectedRoute to gate portal routes.
 */
import { createContext, useContext, useState, useEffect } from 'react'
import api from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (!token) {
      setLoading(false)
      return
    }

    api
      .get('/auth/me')
      .then((res) => setUser(res.data))
      .catch(() => {
        localStorage.removeItem('token')
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  async function login(email, password) {
    const form = new URLSearchParams()
    form.append('username', email)
    form.append('password', password)

    const res = await api.post('/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })

    localStorage.setItem('token', res.data.access_token)
    setUser(res.data.user)
    return res.data.user
  }

  async function register({ email, password, name, role, phone }) {
    await api.post('/auth/register', { email, password, name, role, phone })
    // Registration doesn't return a token - log in right after so the
    // person doesn't have to re-enter their credentials immediately.
    return login(email, password)
  }

  function logout() {
    localStorage.removeItem('token')
    setUser(null)
  }

  const value = { user, loading, login, register, logout }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}
