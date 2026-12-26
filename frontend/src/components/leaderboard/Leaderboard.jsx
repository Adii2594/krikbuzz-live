import { useEffect, useState } from 'react'
import api from '../../api/client.js'

export default function Leaderboard({ refresh }) {
  const [entries, setEntries] = useState(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    api.get('/api/matches/demo/leaderboard')
      .then((res) => { setEntries(res.data.entries); setFailed(false) })
      .catch(() => setFailed(true))
  }, [refresh])

  return (
    <section className="mt-4 overflow-x-auto rounded-xl border border-slate-800 p-4">
      <h2 className="text-xl font-bold">Leaderboard</h2>
      {failed && <p role="alert" className="text-red-400">Could not load the leaderboard</p>}
      {!failed && !entries && <p>Loading…</p>}
      {entries?.length === 0 && <p>No predictions yet.</p>}
      {entries?.length > 0 && (
        <table className="mt-2 w-full text-left">
          <thead className="text-slate-400">
            <tr><th>Rank</th><th>Player</th><th>Points</th><th>Correct</th></tr>
          </thead>
          <tbody>
            {entries.map((e) => (
              <tr key={e.user_id} className="border-t border-slate-800">
                <td>{e.rank}</td><td>{e.username}</td><td>{e.total_points}</td><td>{e.correct_predictions}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
