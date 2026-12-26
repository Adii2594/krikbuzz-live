import { Trophy, Medal } from "lucide-react";

export default function LeaderboardPanel({ entries = [], loading = false }) {
  return (
    <div className="card-surface overflow-hidden">
      <div className="px-5 py-3.5 border-b border-navy-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Trophy className="h-4 w-4 text-amber-400" />
          <h2 className="font-display font-bold text-base text-white">
            Prediction Leaderboard
          </h2>
        </div>
        <span className="text-xs text-slate-400">
          {entries.length} fan{entries.length === 1 ? "" : "s"}
        </span>
      </div>

      {loading ? (
        <div className="p-5 space-y-2">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-10 rounded-lg bg-navy-800/60 animate-pulse" />
          ))}
        </div>
      ) : entries.length === 0 ? (
        <div className="p-8 text-center text-sm text-slate-500">
          No predictions scored yet. Make a prediction to claim #1!
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-navy-800 bg-navy-950/40">
                <th className="py-2.5 px-4 text-left">Rank</th>
                <th className="py-2.5 px-4 text-left">Fan</th>
                <th className="py-2.5 px-3 text-right">Exact</th>
                <th className="py-2.5 px-3 text-right hidden sm:table-cell">Acc</th>
                <th className="py-2.5 px-4 text-right">Points</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800/60">
              {entries.map((row) => (
                <tr key={row.user_id} className="hover:bg-navy-800/30 transition">
                  <td className="py-2.5 px-4 font-mono font-bold">
                    {row.rank <= 3 ? (
                      <span
                        className={`inline-flex items-center gap-1 ${
                          row.rank === 1
                            ? "text-amber-400"
                            : row.rank === 2
                            ? "text-slate-300"
                            : "text-amber-600"
                        }`}
                      >
                        <Medal className="h-3.5 w-3.5" />
                        {row.rank}
                      </span>
                    ) : (
                      <span className="text-slate-400">{row.rank}</span>
                    )}
                  </td>
                  <td className="py-2.5 px-4">
                    <p className="font-medium text-slate-100">{row.user_name}</p>
                    <p className="text-[10px] text-slate-500">
                      {row.recent_points?.length > 0
                        ? `Recent: ${row.recent_points.map((p) => `+${p}`).join(", ")}`
                        : `${row.total_predictions} submitted`}
                    </p>
                  </td>
                  <td className="py-2.5 px-3 text-right font-mono text-slate-300 tabular-nums">
                    {row.correct_predictions}/{row.scored_predictions}
                  </td>
                  <td className="py-2.5 px-3 text-right font-mono text-slate-400 tabular-nums hidden sm:table-cell">
                    {row.accuracy_pct}%
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono font-bold text-pitch-400 tabular-nums">
                    {row.total_points}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
