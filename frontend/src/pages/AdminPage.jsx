import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client.js'

export default function AdminPage() {
  const [users, setUsers] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .get('/api/admin/users')
      .then((res) => setUsers(res.data))
      .catch(() => setError('Could not load users'))
  }, [])

  return (
    <main className="mx-auto max-w-xl p-6">
      <Link to="/" className="text-emerald-400 underline">Home</Link>
      <h1 className="mt-3 text-2xl font-bold">Admin: users</h1>
      {error && <p role="alert" className="text-red-400">{error}</p>}
      <ul className="mt-4 space-y-2">
        {users.map((u) => (
          <li key={u.id} className="rounded-lg border border-slate-800 p-3">
            {u.username} · {u.email} · <strong>{u.role}</strong>
          </li>
        ))}
      </ul>
    </main>
  )
}
