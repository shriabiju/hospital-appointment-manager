/**
 * Axios instance with baseURL from VITE_API_BASE_URL and a request
 * interceptor that attaches the JWT (read from localStorage, written by
 * AuthContext on login) to every outgoing request.
 */
import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export default api
