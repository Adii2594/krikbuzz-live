import { useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

const field = 'w-full rounded-lg border border-slate-700 bg-slate-900 p-3'

export default function AuthPage({ mode }) {
  const signup = mode === 'signup'
  const { user, authenticate } = useAuth()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      const body = Object.fromEntries(new FormData(event.target))
      await authenticate(`/api/auth/${mode}`, body)
    } catch (err) {
      const problem = err.response?.data?.error
      const details = problem?.details?.map((d) => `${d.field.replace('body.', '')}: ${d.message}`)
      setError(details?.join('. ') || problem?.message || 'Cannot reach the server')
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-sm p-6">
      <h1 className="text-2xl font-bold text-emerald-400">{signup ? 'Sign up' : 'Log in'}</h1>
      <form onSubmit={handleSubmit} className="mt-4 space-y-3">
        {signup && (
          <input name="username" aria-label="Username" placeholder="Username" required minLength={3} maxLength={30} className={field} />
        )}
        <input name="email" type="email" aria-label="Email" placeholder="Email" required className={field} />
        <input name="password" type="password" aria-label="Password" placeholder="Password" required minLength={signup ? 8 : 1} className={field} />
        {error && <p role="alert" className="text-red-400">{error}</p>}
        <button disabled={busy} className="w-full rounded-lg bg-emerald-600 p-3 font-semibold disabled:opacity-50">
          {busy ? 'Please wait…' : signup ? 'Create account' : 'Log in'}
        </button>
      </form>
      <Link to={signup ? '/login' : '/signup'} className="mt-4 block text-emerald-400 underline">
        {signup ? 'I already have an account' : 'Create an account'}
      </Link>
    </main>
  )
}
