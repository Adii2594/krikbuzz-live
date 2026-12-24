import { useEffect, useState } from 'react'
import api from '../api/client.js'
import useMatchSocket from '../hooks/useMatchSocket.js'

export default function HomePage() {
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
      <p className="mt-2 text-slate-400">Real-Time Cricket Match Centre</p>
      <div className="mt-6 space-y-2 rounded-xl border border-slate-800 p-4">
        <p>REST API: <strong>{apiStatus}</strong></p>
        <p>WebSocket: <strong>{socketStatus}</strong></p>
      </div>
    </main>
  )
}