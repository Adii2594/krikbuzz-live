import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../../api/client.js'
import { useAuth } from '../../context/AuthContext.jsx'

const URL = '/api/matches/demo/predictions'
const BUCKETS = ['0-5', '6-10', '11+']
const box = 'mt-4 rounded-xl border border-slate-800 p-4'

export default function PredictionPanel({ refresh }) {
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [choice, setChoice] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const fan = user?.role === 'fan'

  const load = useCallback(() => {
    if (!fan) return
    api.get(`${URL}/me`)
      .then((res) => setData(res.data))
      .catch(() => setMessage('Could not load predictions'))
  }, [fan])

  useEffect(load, [load, refresh])

  if (!user) return <p className={box}><Link to="/login" className="underline">Log in</Link> to predict the next over.</p>
  if (!fan) return <p className={box}>Predictions are for fan accounts.</p>
  if (!data) return <p className={box}>{message || 'Loading predictions…'}</p>

  const find = (innings, over) =>
    data.predictions.find((p) => p.game_no === data.game_no && p.innings === innings && p.over === over)
  const mine = find(data.open_innings, data.open_over)
  const locked = data.predictions.filter((p) => !mine || p.id !== mine.id)

  async function submit() {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await api.post(URL, { innings: data.open_innings, over: data.open_over, bucket: choice })
      setMessage(`Saved: ${choice} runs in over ${data.open_over}`)
      setChoice('')
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Could not save your prediction')
    }
    setBusy(false)
    load()
  }

  return (
    <section className={box}>
      <h2 className="text-xl font-bold">Predict the next over</h2>
      <p className="text-slate-400">Innings {data.innings} · current over {data.current_over}</p>
      {!data.open_over && <p className="mt-2">Predictions are closed until the next match.</p>}
      {data.open_over && (mine ? (
        <p className="mt-2 text-emerald-400">Your pick for over {mine.over}: {mine.bucket}</p>
      ) : (
        <>
          <p className="mt-2">Runs in over {data.open_over} (innings {data.open_innings})</p>
          <div className="mt-2 grid grid-cols-3 gap-2">
            {BUCKETS.map((b) => (
              <button key={b} onClick={() => setChoice(b)} aria-pressed={choice === b}
                className={`rounded-lg border p-3 ${choice === b ? 'border-emerald-400 bg-emerald-900' : 'border-slate-700'}`}>
                {b}
              </button>
            ))}
          </div>
          <button onClick={submit} disabled={!choice || busy}
            className="mt-3 w-full rounded-lg bg-emerald-600 p-3 font-semibold disabled:opacity-50">
            {busy ? 'Saving…' : 'Submit prediction'}
          </button>
        </>
      ))}
      {message && <p role="status" className="mt-2 text-emerald-400">{message}</p>}
      {error && <p role="alert" className="mt-2 text-red-400">{error}</p>}
      <ul className="mt-3 text-sm text-slate-300">
        {locked.length === 0 && <li>No earlier predictions.</li>}
        {locked.slice(0, 5).map((p) => (
          <li key={p.id}>
            Match {p.game_no}, innings {p.innings}, over {p.over}: {p.bucket} · {p.settled ? `${p.points} pts` : '🔒 waiting'}
          </li>
        ))}
      </ul>
    </section>
  )
}
