import { createContext, useContext, useEffect, useState } from 'react'
import api from '../api/client.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem('token')))

  useEffect(() => {
    if (!localStorage.getItem('token')) return
    api
      .get('/api/auth/me')
      .then((res) => setUser(res.data))
      .catch((err) => {
        if (err.response?.status === 401) localStorage.removeItem('token')
      })
      .finally(() => setLoading(false))
  }, [])

  async function authenticate(path, body) {
    const { data } = await api.post(path, body)
    localStorage.setItem('token', data.access_token)
    setUser(data.user)
  }

  function logout() {
    localStorage.removeItem('token')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, authenticate, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
