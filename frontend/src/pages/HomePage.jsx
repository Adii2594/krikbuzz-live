import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client.js'
import { useAuth } from '../context/AuthContext.jsx'
import useMatchSocket from '../hooks/useMatchSocket.js'

export default function HomePage() {
  const { user, logout } = useAuth()
  const [apiStatus, setApiStatus] = useState('checking')
  const socketStatus = useMatchSocket('demo')

  useEffect(() => {
    api
      .get('/api/health')
      .then(() => setApiStatus('connected'))
      .catch(() => setApiStatus('offline'))
  }, [])

  return (
    <main className="mx-auto max-w-xl p-6">
      <h1 className="text-3xl font-bold text-emerald-400">Krikbuzz Live</h1>
      <nav className="mt-3 flex gap-4 text-emerald-400">
        {user ? (
          <>
            <span className="text-slate-300">{user.username} ({user.role})</span>
            {user.role === 'admin' && <Link to="/admin">Admin</Link>}
            <button onClick={logout}>Log out</button>
          </>
        ) : (
          <>
            <Link to="/login">Log in</Link>
            <Link to="/signup">Sign up</Link>
          </>
        )}
      </nav>
      <div className="mt-6 space-y-2 rounded-xl border border-slate-800 p-4">
        <p>REST API: <strong>{apiStatus}</strong></p>
        <p>WebSocket: <strong>{socketStatus}</strong></p>
      </div>
    </main>
  )
}
